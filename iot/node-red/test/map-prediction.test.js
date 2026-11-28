'use strict';

// Tests for the "Map prediction or unavailable" function node in flow.json.
// Run with: node iot/node-red/test/map-prediction.test.js
// The function body is loaded from flow.json, so the test checks the deployed logic.

const assert = require('assert');
const fs = require('fs');
const path = require('path');

const FLOW_PATH = path.join(__dirname, '..', 'flow.json');
const MAP_NODE_NAME = 'Map prediction or unavailable';
const THINGSBOARD_URL = 'http://tb.test:8080';
const ACCESS_TOKEN = 'test-token';

function loadMapFunction() {
    const flow = JSON.parse(fs.readFileSync(FLOW_PATH, 'utf8'));
    const node = flow.find((candidate) => candidate.name === MAP_NODE_NAME);
    if (!node) {
        throw new Error(`Node "${MAP_NODE_NAME}" not found in ${FLOW_PATH}`);
    }
    return new Function('msg', 'env', node.func);
}

const mapMessage = loadMapFunction();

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
    get: (key) => ({ THINGSBOARD_URL, THINGSBOARD_ACCESS_TOKEN: ACCESS_TOKEN })[key],
};

// Simulates one HTTP round trip: either a response (statusCode + body) or a request error.
function runMap({ statusCode, body, error }) {
    return mapMessage({ sensor: SENSOR, statusCode, payload: body, error }, env);
}

function successResponse(overrides = {}) {
    return { statusCode: 200, body: { ...VALID_PREDICTION, ...overrides } };
}

function valuesOf(result) {
    return result.payload.values;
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
    assert.strictEqual(result.payload.ts, Date.parse(SENSOR.timestamp_utc));
    assert.strictEqual(result.error, undefined);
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
