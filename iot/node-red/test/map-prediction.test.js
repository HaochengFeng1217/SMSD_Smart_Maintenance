'use strict';

// Tests for the request, prediction and watchdog functions in flow.json.
// Run with: node iot/node-red/test/map-prediction.test.js
// The function body is loaded from flow.json, so the test checks the deployed logic.

const assert = require('assert');
const fs = require('fs');
const path = require('path');

const FLOW_PATH = path.join(__dirname, '..', 'flow.json');
const FLOW = JSON.parse(fs.readFileSync(FLOW_PATH, 'utf8'));
const FRESHNESS_MS = 15000;
const THINGSBOARD_URL = 'http://tb.test:8080';
const ACCESS_TOKEN = 'test-token';

function loadFunction(id) {
    const node = FLOW.find((candidate) => candidate.id === id);
    assert.ok(node, `Node ${id} not found in ${FLOW_PATH}`);
    return new Function('msg', 'env', 'node', 'flow', 'Date', node.func);
}

const parseMessage = loadFunction('smd-parse');
const mapMessage = loadFunction('smd-map');

const SENSOR = {
    device_id: 'machine-001',
    timestamp_utc: '2026-11-28T12:00:00Z',
    type: 'L',
    air_temperature_k: 298.1,
    process_temperature_k: 308.6,
    rotational_speed_rpm: 1550,
    torque_nm: 40.0,
    tool_wear_min: 120,
};

const VALID_PREDICTION = {
    predicted_failure: false,
    model_version: 'v1',
    model_score: 0.12,
    risk_level: 'low',
    warning: 'Keine Auffälligkeiten',
};

const env = {
    get: (key) => ({ THINGSBOARD_URL, THINGSBOARD_ACCESS_TOKEN: ACCESS_TOKEN, PREDICTION_API_URL: 'http://api.test:8000' })[key],
};

// Execute the deployed function bodies with a fake shared Node-RED flow context
// and deterministic clock. No broker, HTTP server or real timeout is needed.
function harness(start = Date.parse(SENSOR.timestamp_utc)) {
    let now = start;
    const data = new Map();
    const node = { warn: () => {}, error: () => {} };
    const flow = { get: key => data.get(key), set: (key, value) => data.set(key, value) };
    class ClockDate extends Date {
        static now() { return now; }
    }
    function at(elapsed) { now = start + elapsed; }
    return {
        request(sensor = SENSOR, elapsed = 0) {
            at(elapsed);
            return parseMessage({payload: JSON.stringify(sensor)}, env, node, flow, ClockDate);
        },
        invalidRequest(payload, elapsed) {
            at(elapsed);
            return parseMessage({payload}, env, node, flow, ClockDate);
        },
        response(request, { statusCode, body, error }, elapsed = 1) {
            at(elapsed);
            return mapMessage({ ...request, statusCode, payload: body, error }, env, node, flow, ClockDate);
        },
        tick(elapsed) {
            at(elapsed);
            return mapMessage({checkFreshness: true}, env, node, flow, ClockDate);
        },
    };
}

function runMap(response) {
    const runtime = harness();
    return runtime.response(runtime.request(), response);
}

function successResponse(overrides = {}) {
    return { statusCode: 200, body: { ...VALID_PREDICTION, ...overrides } };
}

function valuesOf(result) {
    const entries = Array.isArray(result.payload) ? result.payload : [result.payload];
    return Object.assign({}, ...entries.map(entry => entry.values));
}

const cases = [];
function test(name, fn) {
    cases.push({ name, fn });
}

test('valid prediction maps to ok with success reason', () => {
    const values = valuesOf(runMap(successResponse()));
    assert.strictEqual(values.prediction_status, 'ok');
    assert.strictEqual(values.prediction_reason, 'Vorhersage erfolgreich');
    assert.strictEqual(values.risk_level, 'low');
    assert.strictEqual(values.model_version, 'v1');
});

test('connection refused maps to unavailable with error code as reason', () => {
    const values = valuesOf(runMap({ error: { code: 'ECONNREFUSED' } }));
    assert.strictEqual(values.prediction_status, 'unavailable');
    assert.strictEqual(values.risk_level, 'unavailable');
    assert.strictEqual(values.prediction_reason, 'API nicht erreichbar: ECONNREFUSED');
});

test('request timeout maps to unavailable', () => {
    const values = valuesOf(runMap({ error: { code: 'ETIMEDOUT' } }));
    assert.strictEqual(values.prediction_status, 'unavailable');
    assert.strictEqual(values.risk_level, 'unavailable');
});

test('503 MODEL_NOT_READY maps to unavailable and never to low risk', () => {
    const values = valuesOf(
        runMap({ statusCode: 503, body: { error: { code: 'MODEL_NOT_READY' } } }),
    );
    assert.strictEqual(values.prediction_status, 'unavailable');
    assert.strictEqual(values.risk_level, 'unavailable');
    assert.strictEqual(values.prediction_reason, 'API-Antwort 503 MODEL_NOT_READY');
});

test('200 with unknown risk level maps to unavailable', () => {
    const values = valuesOf(runMap(successResponse({ risk_level: 'critical' })));
    assert.strictEqual(values.prediction_status, 'unavailable');
    assert.strictEqual(values.prediction_reason, 'Ungültige Antwort der API');
});

test('200 with model score outside 0..1 maps to unavailable', () => {
    const values = valuesOf(runMap(successResponse({ model_score: 1.7 })));
    assert.strictEqual(values.prediction_status, 'unavailable');
});

test('200 with empty body maps to unavailable', () => {
    const values = valuesOf(runMap({ statusCode: 200, body: null }));
    assert.strictEqual(values.prediction_status, 'unavailable');
});

test('recovery: unavailable is followed by ok on the next valid response', () => {
    const failed = valuesOf(runMap({ error: { code: 'ECONNREFUSED' } }));
    assert.strictEqual(failed.prediction_status, 'unavailable');
    const recovered = valuesOf(runMap(successResponse()));
    assert.strictEqual(recovered.prediction_status, 'ok');
    assert.strictEqual(recovered.prediction_reason, 'Vorhersage erfolgreich');
});

test('output targets ThingsBoard telemetry endpoint with sensor timestamp', () => {
    const result = runMap({ error: { code: 'ECONNREFUSED' } });
    assert.strictEqual(result.url, `${THINGSBOARD_URL}/api/v1/${ACCESS_TOKEN}/telemetry`);
    assert.strictEqual(result.method, 'POST');
    assert.strictEqual(result.payload[0].ts, Date.parse(SENSOR.timestamp_utc));
    assert.strictEqual(result.payload[1].ts, Date.parse(SENSOR.timestamp_utc) + 1);
    assert.strictEqual(result.payload[0].values.torque_nm, SENSOR.torque_nm);
    assert.strictEqual(result.error, undefined);
});

test('watchdog is configured to tick once per second, including after start', () => {
    const watchdog = FLOW.find(node => node.id === 'smd-watchdog');
    assert.strictEqual(watchdog.type, 'inject');
    assert.strictEqual(watchdog.once, true);
    assert.strictEqual(watchdog.repeat, '1');
    assert.deepStrictEqual(watchdog.props, [{p: 'checkFreshness', v: 'true', vt: 'bool'}]);
    assert.deepStrictEqual(watchdog.wires, [['smd-map']]);
});

test('startup without telemetry emits stale after 15 seconds, once', () => {
    const runtime = harness();
    assert.strictEqual(runtime.tick(0), null);
    assert.strictEqual(runtime.tick(FRESHNESS_MS - 1), null);
    const output = runtime.tick(FRESHNESS_MS);
    assert.deepStrictEqual(valuesOf(output), {
        prediction_status: 'stale',
        prediction_reason: 'Seit mindestens 15 Sekunden keine neuen Sensordaten',
        risk_level: 'stale',
        warning: 'Keine aktuellen Sensordaten',
    });
    assert.strictEqual(output.payload.ts, Date.parse(SENSOR.timestamp_utc) + FRESHNESS_MS);
    assert.strictEqual(output.url, `${THINGSBOARD_URL}/api/v1/${ACCESS_TOKEN}/telemetry`);
    assert.strictEqual(runtime.tick(FRESHNESS_MS + 1000), null);
    assert.strictEqual(runtime.tick(FRESHNESS_MS * 3), null);
});

test('pause and fresh response preserve sensor timestamps and supersede stale status', () => {
    const runtime = harness();
    const prior = runtime.response(runtime.request(), successResponse(), 1);
    assert.strictEqual(valuesOf(prior).prediction_status, 'ok');
    assert.strictEqual(runtime.tick(FRESHNESS_MS - 1), null);
    const stale = runtime.tick(FRESHNESS_MS);
    assert.strictEqual(valuesOf(stale).prediction_status, 'stale');
    assert.strictEqual(runtime.tick(FRESHNESS_MS), null);
    const fresh = {...SENSOR, torque_nm: 42,
        timestamp_utc: new Date(Date.parse(SENSOR.timestamp_utc) + FRESHNESS_MS).toISOString()};
    const recovery = runtime.response(runtime.request(fresh, FRESHNESS_MS), successResponse(), FRESHNESS_MS);
    assert.strictEqual(valuesOf(recovery).prediction_status, 'ok');
    assert.strictEqual(recovery.payload[0].ts, Date.parse(fresh.timestamp_utc));
    assert.strictEqual(recovery.payload[0].values.torque_nm, 42);
    assert.ok(recovery.payload[1].ts > stale.payload.ts);
    assert.strictEqual(runtime.tick(FRESHNESS_MS * 2 - 1), null);
    assert.strictEqual(valuesOf(runtime.tick(FRESHNESS_MS * 2)).prediction_status, 'stale');
});

test('watchdog measures age of sensor arrivals rather than API response time', () => {
    const runtime = harness();
    const request = runtime.request(SENSOR, 1000);
    runtime.response(request, successResponse(), 4000);
    assert.strictEqual(runtime.tick(FRESHNESS_MS + 999), null);
    assert.strictEqual(valuesOf(runtime.tick(FRESHNESS_MS + 1000)).prediction_status, 'stale');
});

test('late API responses cannot replace stale or newly recovered state', () => {
    const runtime = harness();
    const pending = runtime.request();
    assert.strictEqual(valuesOf(runtime.tick(FRESHNESS_MS)).prediction_status, 'stale');
    const fresh = {...SENSOR, timestamp_utc: new Date(Date.parse(SENSOR.timestamp_utc) + FRESHNESS_MS).toISOString()};
    const recovery = runtime.request(fresh, FRESHNESS_MS + 1);
    assert.strictEqual(runtime.response(pending, successResponse(), FRESHNESS_MS + 2), null);
    assert.strictEqual(valuesOf(runtime.response(recovery, successResponse(), FRESHNESS_MS + 3)).prediction_status, 'ok');
    assert.strictEqual(runtime.response(pending, successResponse(), FRESHNESS_MS + 4), null);
});

test('responses delivered out of order or repeated are not republished', () => {
    const runtime = harness();
    const first = runtime.request();
    const second = runtime.request({...SENSOR, torque_nm: 41}, 1);
    const result = runtime.response(second, successResponse(), 2);
    assert.strictEqual(valuesOf(result).torque_nm, 41);
    assert.strictEqual(runtime.response(first, successResponse(), 3), null);
    assert.strictEqual(runtime.response(second, successResponse(), 4), null);
});

test('identical or older telemetry does not reset stale clock; same-second different rows do', () => {
    const runtime = harness();
    const original = runtime.request();
    const reordered = Object.fromEntries(Object.entries(SENSOR).reverse());
    assert.strictEqual(runtime.request(reordered, 2000), null);
    assert.strictEqual(runtime.request({...SENSOR, timestamp_utc: '2026-11-28T11:59:59Z'}, 4000), null);
    const different = runtime.request({...SENSOR, torque_nm: 43}, 5000);
    assert.ok(different);
    assert.notStrictEqual(original.telemetrySequence, different.telemetrySequence);
    assert.strictEqual(runtime.tick(FRESHNESS_MS + 4999), null);
    assert.strictEqual(valuesOf(runtime.tick(FRESHNESS_MS + 5000)).prediction_status, 'stale');
});

test('malformed JSON and missing timestamps do not reset freshness', () => {
    const runtime = harness();
    runtime.request();
    assert.strictEqual(runtime.invalidRequest('{', 4000), null);
    assert.strictEqual(runtime.invalidRequest('{}', 5000), null);
    assert.strictEqual(runtime.invalidRequest('{"timestamp_utc":"invalid"}', 6000), null);
    assert.strictEqual(valuesOf(runtime.tick(FRESHNESS_MS)).prediction_status, 'stale');
});

test('422 validation changes stale to unavailable without publishing invalid measurements', () => {
    const runtime = harness();
    runtime.tick(0);
    const stale = runtime.tick(FRESHNESS_MS);
    const fresh = runtime.request({...SENSOR, torque_nm: -1}, FRESHNESS_MS + 1);
    const unavailable = runtime.response(fresh, {statusCode: 422, body: {error: {code: 'INVALID_INPUT'}}}, FRESHNESS_MS + 2);
    assert.strictEqual(valuesOf(unavailable).prediction_status, 'unavailable');
    assert.strictEqual(valuesOf(unavailable).risk_level, 'unavailable');
    assert.strictEqual(valuesOf(unavailable).torque_nm, undefined);
    assert.strictEqual(valuesOf(unavailable).air_temperature_k, undefined);
    assert.ok(unavailable.payload.ts > stale.payload.ts);
    assert.strictEqual(Array.isArray(unavailable.payload), false);
});

test('422 omits the measurement batch even when individual measurements look valid', () => {
    const rejected = runMap({statusCode: 422, body: {error: {code: 'INVALID_INPUT'}}});
    assert.strictEqual(valuesOf(rejected).prediction_status, 'unavailable');
    assert.strictEqual(valuesOf(rejected).prediction_reason, 'API-Antwort 422 INVALID_INPUT');
    assert.strictEqual(valuesOf(rejected).torque_nm, undefined);
});

test('API outage preserves valid readings but excludes malformed measurements', () => {
    const runtime = harness();
    const valid = runtime.request();
    const first = runtime.response(valid, {error: {code: 'ECONNREFUSED'}}, 1);
    assert.strictEqual(valuesOf(first).torque_nm, SENSOR.torque_nm);
    const invalid = runtime.request({...SENSOR, torque_nm: '40'}, 2);
    const second = runtime.response(invalid, {error: {code: 'ECONNREFUSED'}}, 3);
    assert.strictEqual(valuesOf(second).prediction_status, 'unavailable');
    assert.strictEqual(valuesOf(second).torque_nm, undefined);
    assert.strictEqual(Array.isArray(second.payload), false);
});

let failures = 0;
for (const { name, fn } of cases) {
    try {
        fn();
        console.log(`ok   - ${name}`);
    } catch (error) {
        failures += 1;
        console.log(`FAIL - ${name}\n       ${error.message}`);
    }
}
console.log(`\n${cases.length - failures}/${cases.length} passed`);
process.exit(failures === 0 ? 0 : 1);
