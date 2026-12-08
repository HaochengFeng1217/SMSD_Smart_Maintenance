# Local integration test

- **Date** 1 December 2026
- **Code tested** `integration/ml-iot` at `740c950`
- **Environment** local Mac with Docker Desktop, Mosquitto, Node-RED, ThingsBoard 4.0.1 and the trained FastAPI service
- **Device** `machine-001`

Follow the [IoT setup guide](../iot/README.md) for startup, device setup and imports.
The test confirmed that the local device token matched the ThingsBoard device and
that the imported dashboard's `Machine` alias referenced that device.

Each test message was published to MQTT. Node-RED called the real prediction API
and forwarded the result to ThingsBoard. The latest device telemetry was checked
after each message. The last high-risk result was also visible on the dashboard
alongside the sensor readings.

| Input | Prediction status | Risk | Model score |
| --- | --- | --- | ---: |
| AI4I CSV row 0 (zero-based position) | `ok` | `low` | 0 |
| AI4I CSV row 50 | `ok` | `high` | 0.95736 |
| Row 0 with torque set to -1 Nm for input validation | `unavailable` | `unavailable` | — |
| Row 50 replayed after the invalid input | `ok` | `high` | 0.95736 |

These are integration checks using independent synthetic dataset records. The
scores are uncalibrated. See the [ML experiment report](ml-phase2-results.md)
for held-out model performance.

## Restart and recovery test on 2 December 2026

The Mac's Docker Desktop and services were stopped before the test. Starting the
saved Compose project restored the Node-RED flow and ThingsBoard device from
their existing volumes. This test reused the local installation and model files
at the code state of `76b17bc`.

| Step | Observed in ThingsBoard |
| --- | --- |
| Start the API and send CSV position 0 | `ok`, `low`, score 0 |
| Send CSV position 50 | `ok`, `high`, score 0.95736 |
| Stop the API process and replay position 50 | `unavailable`, reason `ECONNREFUSED` |
| Restart the API, confirm readiness and replay position 50 | New `ok`, `high`, score 0.95736 |
| Pause publishing for 25 seconds | Latest telemetry still contains the previous `ok` and `high` with the same risk timestamp. The dashboard cards display the last update time. |

When no MQTT messages arrive, the deployed flow does not generate an explicit
stale status. The dashboard still displays the last result alongside its update
time. Select a freshness window and verify an explicit stale indication before
treating the last result as current in the demo.

At that time, remaining acceptance checks included a clean setup, broker
disconnect and recovery, request timeouts and duplicate messages. See the
9 December final acceptance below and the [checklist](requirements.md).

## Final presentation acceptance — 9 December 2026

- **Code tested:** `a7ad9ca` on `integration/ml-iot`
- **Environment:** local Apple Silicon Mac; Python 3.11.11; Docker Desktop
  host networking; Mosquitto 2.1.4; Node-RED 5.0.10 (Node.js 24.22.3);
  ThingsBoard 4.0.1. Compose now pins the verified multi-platform image digests.
- **Data/model:** original checksum-verified AI4I 2020 CSV, the existing trusted
  Phase 2 pipeline and its matching metadata (no retraining or changed threshold).
- **Procedure:** [presentation runbook](demo-runbook.md). The curated MQTT replay
  client was used for the real CSV cases. Observations were checked against the
  latest ThingsBoard telemetry and its timestamps; the dashboard was also opened
  in Safari to verify the visible state and replay charts.

| Scenario | Observed result |
| --- | --- |
| CSV position 0 | `ok`, `low`, score 0 |
| CSV position 50 | `ok`, `high`, score 0.9573611111, model warning |
| Position 0 with torque changed to -1 Nm | `unavailable`, reason `API-Antwort 422 INVALID_INPUT`; invalid torque was not stored as new sensor telemetry |
| Replay valid position 50 | `ok`, `high` with a fresh prediction |
| Send malformed JSON | Dropped; latest prediction timestamp unchanged |
| Send an exact duplicate of the latest payload | Dropped; latest prediction timestamp unchanged |
| Pause publication | `stale`, `stale`, reason `Seit mindestens 15 Sekunden keine neuen Sensordaten`; only status/risk/reason/warning changed, original sensor and model timestamps were preserved; no repeated stale update observed |
| Replay a fresh valid record | `ok`, `high` restored |
| Stop FastAPI, replay valid input | `unavailable`, reason `ECONNREFUSED`; restart restored `ok`, `high` |
| Controlled HTTP delay (server held response for 8 seconds) | `unavailable`, reason `no response from server`, observed after about 5.2 seconds; real API restoration recovered `ok`, `high` |
| Stop MQTT broker | `stale` when the freshness window elapsed; restart broker and replay → `ok`, `high` |
| Dashboard | Visible green `ok` / red `high` and gray `stale` cards with the model/service warning. Four sensor charts show separate replay points from the last five minutes, with K, rpm, Nm and min units. |

The delay test used a controlled temporary HTTP server only to exercise the
error path; successful scores came from the real model. MQTT acknowledgment
alone is not evidence of an end-to-end prediction. These are demonstration
checks, not production reliability or latency benchmarks.

### Automated and reproducibility checks

- A new local Python 3.11.11 virtual environment was created from the repository
  locks; `uv pip check` found all 120 installed packages compatible.
- `SMSD_TEST_REAL_MODEL=1 python -m pytest -q`: **51 passed**, including real
  saved-model/CSV consistency (three dependency deprecation warnings).
- `node iot/node-red/test/map-prediction.test.js`: **20/20 passed**, including
  stale/late-response handling, recovery, duplicates and input-validation cases.
- Recomputed all 2,000 held-out scores and split membership from the saved model
  and source CSV. The score hash and reported metrics match the committed
  [Phase 2 metrics](ml-phase2-metrics.json). Twelve additional direct/API
  comparisons on held-out samples matched, including both classes.
- Checked repository paths, examples, notebook execution records and dependency
  locks. The CSV, trained artifact, local virtual environment and credentials
  are ignored; the sampled credential-pattern and historical filename checks
  found no committed credential files or model/dataset binaries. This is not a
  full security audit.

### Fresh setup on the same Mac

An additional isolated test used new Docker named volumes and the newly created
Python environment. The saved project volumes were stopped but not modified or
deleted. Started the pinned ThingsBoard/MQTT services, created a new `machine-001`
device and matching local token, imported the exported dashboard and bound its
Machine alias, then imported and deployed the current flow into a fresh Node-RED
instance. With no telemetry, the new flow reported `stale`; replaying CSV
positions 0 and 50 returned `ok`/`low` (score 0) and `ok`/`high`
(score 0.9573611111). The temporary volumes were removed after the passed test.
The original prepared demo remains available on this Mac. The actual presentation
computer, projector and network still require a joint rehearsal.

### Limits

The watchdog requires working Node-RED and ThingsBoard; its single attempted
stale notification is not durably queued or retried if ThingsBoard is down at
that moment. Restore the services and send a fresh record before interpreting
any old status. Numeric model scores retained in ThingsBoard for earlier
records must not be interpreted as current when status is `unavailable` or
`stale`. The duplicate guard is limited to the latest sample and source order
within the single-device flow, not durable exactly-once delivery. The service
is a local synthetic-record prototype, not an industrial alarm/RUL system.
