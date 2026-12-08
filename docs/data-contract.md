# Sensor and prediction contract v1

Uses the later trilingual project plan (17 November 2026), page 6 and English Luca prompt, as the canonical starter interface. It supersedes the earlier chat's shorter un-suffixed field example and `failure_risk` output. The PDF explicitly calls the interface proposed: both members must review it before freezing. JSON Schemas formalize the starter; validation/status-code details are repository decisions, not professor requirements.

## Input

Use the same object for MQTT topic `smart-maintenance/machine-001/telemetry` and HTTP `POST /predict` with `Content-Type: application/json`. UTF-8 JSON only; all eight fields are required and extra fields are rejected.

| Field | Type / unit | Rule |
| --- | --- | --- |
| `device_id` | string | non-empty letters/digits/underscore/hyphen; default machine-001 |
| `timestamp_utc` | string | valid UTC ISO timestamp ending Z; replay emission time |
| `type` | string | L, M or H |
| `air_temperature_k` | finite number, kelvin | > 0 |
| `process_temperature_k` | finite number, kelvin | > 0 |
| `rotational_speed_rpm` | finite number, rpm | >= 0 |
| `torque_nm` | finite number, N·m | >= 0 |
| `tool_wear_min` | finite number, minutes | >= 0 |

`contracts/examples/sensor-input.json` is an illustrative hand-written fixture, not a raw dataset record. `device_id` and `timestamp_utc` are transport metadata and MUST be excluded from model features. The other six fields are model inputs. Labels and failure-type outcomes are forbidden. Node-RED forwards this same object to `/predict` and preserves request context to associate responses with the correct device. Replay timestamps indicate emission time, not historical observation time.

## Successful prediction

HTTP 200 returns `predicted_failure` (boolean), `model_version` (non-empty string), `model_score` (finite number in [0,1]), `risk_level` (`low`, `medium`, `high`) and non-empty `warning` (display text). The fixture `prediction-output.example.json` preserves the discussion's **illustrative** 0.73/high/“Maschine überprüfen” example. The starter API does not serve this fixture as a real prediction.

Phase 3 implements real predictions through `ml.api:app`; see `api-integration.md` for the artifact version, validation-selected decision threshold and explicitly unvalidated presentation bands/warnings. No probability calibration or industrial safety guarantees are established. Never infer calibrated probability from a score alone. Luca should label any manual UI fixtures as MOCK and remove them from evaluation evidence.

## HTTP runtime

Run `ml.api:app` for real predictions. `GET /health` returns HTTP 200 and
`model_ready`, which reports whether startup successfully loaded the model.
A valid prediction returns HTTP 200 and the v1 response.

| HTTP status | Error code | Meaning |
| --- | --- | --- |
| 400 | INVALID_JSON | The body could not be parsed as JSON. |
| 413 | PAYLOAD_TOO_LARGE | The request exceeds 16 KiB. |
| 415 | UNSUPPORTED_MEDIA_TYPE | Send Content-Type application/json. |
| 422 | INVALID_INPUT | Request fields or values violate the sensor contract. |
| 503 | MODEL_NOT_READY | The model could not be loaded at startup. |
| 503 | INFERENCE_FAILED | This request could not be scored. Later requests can still be evaluated. |
| 404 | NOT_FOUND | The requested endpoint does not exist. |
| 405 | METHOD_NOT_ALLOWED | The endpoint does not accept that method. |

Errors use the object structure `{"error":{"code":"INVALID_INPUT","message":"..."}}`.
See the [API integration guide](api-integration.md) for launch commands and examples.

The integrated Node-RED flow uses a 5-second HTTP timeout and publishes `unavailable` for API failures. After at least 15 seconds without a new accepted sample, it publishes `stale` once per idle period. These are IoT display states, not additional values in the v1 prediction response. Status updates use a processing timestamp; measurements retain their emission timestamps. HTTP 422 responses do not produce sensor measurements. MQTT uses QoS 1, non-retained messages and clean sessions. The local single-device flow ignores an exact repeat of the latest sample and older source timestamps; this is not general exactly-once delivery or durable deduplication. If Node-RED or ThingsBoard is unavailable, the watchdog cannot guarantee a dashboard update. See [integration tests](integration-validation.md). Do not treat a previous numeric score as current in the `unavailable` or `stale` state. No public credentials.

## Step 1 implementation baseline (19 November 2026)

Haocheng's Step 1/2 implementation fixes **sensor-input v1** as the shared wire
format. Existing field names, validation rules and Luca's simulator are preserved.
No confirmation from Luca is recorded here; joint acceptance remains pending.
Future incompatible changes require an explicit version and agreement from both members.

| CSV predictor | JSON key | Unit / meaning |
| --- | --- | --- |
| `Type` | `type` | L / M / H (categorical product quality) |
| `Air temperature [K]` | `air_temperature_k` | Kelvin (K) |
| `Process temperature [K]` | `process_temperature_k` | Kelvin (K) |
| `Rotational speed [rpm]` | `rotational_speed_rpm` | rpm |
| `Torque [Nm]` | `torque_nm` | Nm (N·m) |
| `Tool wear [min]` | `tool_wear_min` | min |

The CSV is already in these units: do not convert its temperatures again.
For a future Celsius sensor, add 273.15 before constructing the JSON.
Seconds must be divided by 60 to obtain minutes. Metadata is not a predictor.
`Machine failure` is the binary target (0=no failure, 1=failure).
`UDI`, `Product ID`, `TWF`, `HDF`, `PWF`, `OSF`, `RNF` and the target itself
are excluded from predictors and telemetry. Never reconstruct the target from
failure flags or treat a replay timestamp as a historical observation timestamp.
The allowlist in `ml/eda.py` and existing `iot.simulator.map_row` are checked together.

## Phase 3 FastAPI runtime (20 November 2026)

Use `python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000` for real
predictions. The legacy `ml.predict_api` scaffold remains available for the original contract tests.
FastAPI uses strict Pydantic validation plus the checked-in contract validator.
`/docs` exposes the request, response and error schemas through OpenAPI. The authoritative installation, score bands,
Node-RED addressing and runtime examples are in `api-integration.md`.
The decision threshold is taken from the artifact; the medium boundary is half of
that threshold as a presentation convention, not a test-optimized rule. Luca's
joint acceptance and IoT implementation remain pending.
