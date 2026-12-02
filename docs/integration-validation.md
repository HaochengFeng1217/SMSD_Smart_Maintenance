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

Remaining acceptance checks include starting from a clean setup on the demo
machine, broker disconnect and recovery, request timeouts and duplicate messages.
See the [acceptance checklist](requirements.md).
