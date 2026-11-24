# Prediction API integration — Haocheng to Luca

20 November 2026. FastAPI entry point: `ml.api:app`. The legacy standard-library
`ml.predict_api` is retained as a historical scaffold; it still returns 503 and is
not the prediction service. Do not run both on port 8000.

## Install and regenerate

From the repository root on `feature/ml`, install uv if needed, then:

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
uv pip sync --python .venv/bin/python ml/requirements.lock.txt
uv pip install --python .venv/bin/python -r ml/requirements-api.lock.txt
source .venv/bin/activate
uv pip check --python .venv/bin/python
```

The optional API lock is separate and constrained by the unchanged ML lock;
install it after syncing the ML environment. Do not sync the API-only lock alone,
as it does not contain the ML environment. To update the optional lock intentionally:
`uv pip compile ml/requirements-api.txt --python-version 3.11 --universal -o ml/requirements-api.lock.txt`.

Acquire `data/raw/ai4i2020.csv` as described in `ml/README.md`, then:

```sh
python -m ml.src.train
```

This creates ignored `ml/models/phase2_pipeline.joblib` and its adjacent
`phase2_pipeline.metadata.json`, including checksum, dependency versions, model
version and threshold. Training is not needed at API startup if both files already
exist. Only load trusted locally generated artifacts. A checksum detects corruption;
it does not establish trust if an attacker also controls the metadata.

The API checks checksum, ML package versions, threshold/version metadata and an
inference smoke request before reporting ready. It never retrains at startup.
`SMSD_MODEL_PATH=/absolute/path/to/pipeline.joblib` overrides the default; its
matching `.metadata.json` must be beside it. Restart after replacing an artifact.

## Start and check

```sh
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

In another terminal:

```sh
curl -sS http://127.0.0.1:8000/health
curl -sS http://127.0.0.1:8000/predict -H 'Content-Type: application/json' --data-binary @docs/contracts/examples/sensor-input.json
```

`/docs` provides the generated OpenAPI interface. `/health` returns HTTP 200 for
liveness, and `model_ready` must also be checked. Ready responses include version,
decision threshold, risk thresholds and score semantics. Unavailable health has
`status: unavailable`, `model_ready: false`, null model fields and an error code.
Missing/corrupt/incompatible artifacts leave the server alive, with predictions
returning 503. Inspect the local server log, regenerate a trusted artifact and restart.

## Exact v1 request

All eight fields are required. Extra fields and stringified numbers are rejected.
Integer JSON numbers are accepted for numerical measurements; booleans are not.

```json
{
  "device_id": "machine-001",
  "timestamp_utc": "2026-11-20T12:00:00Z",
  "type": "L",
  "air_temperature_k": 298.1,
  "process_temperature_k": 308.6,
  "rotational_speed_rpm": 1550,
  "torque_nm": 40.0,
  "tool_wear_min": 120
}
```

This is a hand-written contract fixture, not an evaluation row.

| Field | Meaning / validation |
| --- | --- |
| device_id | Nonempty letters, digits, underscore or hyphen; required metadata |
| timestamp_utc | Valid UTC ISO string ending Z; emission time, not historical observation time |
| type | L, M or H; nominal category |
| air_temperature_k | Kelvin (K), finite and >0 |
| process_temperature_k | Kelvin (K), finite and >0 |
| rotational_speed_rpm | rpm, finite and >=0 |
| torque_nm | Nm (N·m), finite and >=0 |
| tool_wear_min | Accumulated operating minutes, finite and >=0 |

The CSV already uses these units. Metadata never enters the classifier. `Machine failure`,
UDI, Product ID and TWF/HDF/PWF/OSF/RNF are forbidden in requests. The pipeline computes
process-minus-air temperature (K) and torque × rpm × 2π/60 (W) internally, using exactly
the exported training-fitted transformations. Never send derived features separately.

## Actual response and score policy

The five keys match `docs/contracts/prediction-output.schema.json`. Example below
was actually observed for CSV position 50 in the local HTTP smoke demonstration;
it is not a held-out performance estimate or a universal expected response:

```json
{
  "predicted_failure": true,
  "model_score": 0.957361111111111,
  "risk_level": "high",
  "warning": "Classifier flagged current-record failure; review for inspection. Score is uncalibrated.",
  "model_version": "phase2-random_forest__derived__unweighted-seed42"
}
```

Scores are uncalibrated classifier outputs in [0,1], not guaranteed real-world
failure probabilities. The saved model's validation-selected threshold is
`t = 0.23905555555555555`. Predictions use `score >= t`. Presentation bands:

- low: `0 <= score < t/2`;
- medium: `t/2 <= score < t`;
- high: `score >= t` (the model flags current-record failure).

`t/2 = 0.11952777777777777` is an explicitly chosen **presentation convention**,
not an optimized or calibrated boundary. Neither risk bands nor warning text have
been validated as industrial maintenance instructions. The API reads t from the
artifact, exposes current boundaries in `/health`, and does not retune using test data.
A low response does not guarantee normal operation. Warning strings are advisory
project text, not a measured safe-action policy. No performance or calibration gain
is claimed from adding this service.

## Errors and Node-RED connection

| Status | error.code | Action |
| --- | --- | --- |
| 400 | INVALID_JSON | Fix malformed JSON |
| 413 | PAYLOAD_TOO_LARGE | Keep the request <=16 KiB |
| 415 | UNSUPPORTED_MEDIA_TYPE | Set Content-Type: application/json |
| 422 | INVALID_INPUT | Fix missing/extra fields, types, units or physical domain |
| 503 | MODEL_NOT_READY | Show unavailable. Check the startup logs and artifact pair. |
| 503 | INFERENCE_FAILED | Show this prediction as unavailable. Check server logs. Later requests are still evaluated. |
| 404 / 405 | NOT_FOUND / METHOD_NOT_ALLOWED | Check URL and HTTP method |

Errors have `{"error":{"code":"...","message":"..."}}`. Never interpret an
error, timeout or disconnect as low risk. Preserve request device/timestamp context
outside the response to associate results with the right device; the v1 response
does not echo those fields. Do not reuse an old prediction as a current result.

In Node-RED, build `msg.payload` as the exact eight-field object, use an HTTP Request
node with POST, URL `http://<reachable-api-host>:8000/predict`, header
`Content-Type: application/json`, parsed JSON response and a 5-second timeout.
Check `msg.statusCode` before reading prediction fields. Handle failures through
Catch/Status paths and render unavailable/stale state. HTTP requests from Node-RED
do not require browser CORS. This guide does not create or edit any IoT flow.

`localhost` on Luca's computer means **Luca's computer**, not Haocheng's. If the API
runs on Haocheng's machine, bind it to a reachable interface (for a trusted local
demo, `--host 0.0.0.0`) and use that machine's reachable LAN address, with the port
allowed by its firewall. In Docker, localhost means the container; on Docker Desktop
an API on the host is commonly reachable as `host.docker.internal:8000`. Other hosts
need their appropriate bridge/LAN address. The local service has no authentication
or TLS; this phase does not establish an internet deployment. Coordinate networking
and the v1 contract with Haocheng before joint integration; Luca's acceptance is
not assumed.

## Independent demonstration and tests

With the server running, in another activated terminal:

```sh
python -m ml.demo_client --limit 4 --delay 0.2
python -m pytest -q
SMSD_TEST_REAL_MODEL=1 python -m pytest -q
```

The client reads the real CSV, converts selected records using the existing mapping,
sends HTTP requests, prints requests and actual responses, then verifies that a
negative torque is rejected with 422. It intentionally includes a labeled failure
example for a smoke check; labels never enter the request. This is not an accuracy
experiment. Positions are sample choices, not chronological telemetry. Timestamps
are replay emission times. The client resides in ML and does not replace Luca's
simulator, MQTT, Node-RED or ThingsBoard work.

If you have the local model and metadata but lack the CSV, run
`python -m ml.demo_client --fixture` to send the explicitly labelled, hand-written
contract example. The server still computes the prediction from the loaded model.

The default pytest suite fits a small temporary model and checks loading,
prediction, validation and recovery without downloading a dataset. The opt-in
`SMSD_TEST_REAL_MODEL=1` run also checks the locally generated AI4I model against
six actual CSV rows. These tests use an in-process client and need no running
Uvicorn process. Both exercises verify API behavior. The separate Phase 2 test
split supplies the model performance measurements.

The synthetic AI4I data labels failure in the current record. It provides no reliable
real timestamped machine history and establishes no time-to-failure or RUL capability.
Prior full-file EDA and possible sample dependence limit the existing split results.
False positives can cause unnecessary inspection; false negatives can miss failures.
See `ml-phase2-results.md` for measured performance and limitations.
