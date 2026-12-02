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

Before the presentation, reproduce the setup on the demo machine and verify
API shutdown and restart, broker disconnect and recovery, request timeouts,
duplicate messages, and dashboard behavior when telemetry stops arriving.
Record actual outcomes in the [acceptance checklist](requirements.md).
