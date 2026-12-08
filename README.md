# SMSD_Smart_Maintenance

<p>
<a href="README.md"><kbd><strong>English</strong></kbd></a>
<a href="README.de.md"><kbd>Deutsch</kbd></a>
<a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

Smart Maintenance: a two-person student project by **Haocheng Feng** and **Luca Siewecke**. The goal is to identify machine failure risk from AI4I 2020 records and display it through an IoT service.

**Project status (9 December 2026).** The presentation prototype is on [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot). The complete AI4I 2020 → MQTT → Node-RED → FastAPI → ThingsBoard workflow passed local tests, including a clean Docker-volume setup. Invalid input, API timeouts, broker interruption and recovery were exercised. After 15 seconds without new telemetry the dashboard shows `stale` instead of treating the last prediction as current.

- **[Presentation runbook](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md)** — setup and live demonstration
- [Final acceptance and test results](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md) — 51 Python tests, 20 Node-RED tests and real end-to-end checks
- [Model evaluation and limitations](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md) — held-out F1 82.96%, recall 82.35%, precision 83.58%
- [Acceptance checklist](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/requirements.md)

Use the integration branch for the demonstration on 14 December. The `main` branch retains the original starter scaffold. Rehearsal on the actual presentation computer and course deliverables still need team confirmation.

## Architecture

Dataset record replay → Sensor simulator → Mosquitto MQTT → Node-RED → HTTP prediction API → Node-RED → ThingsBoard dashboard.

Replay represents independent dataset records; it is not a real machine time series. ThingsBoard is the primary dashboard. OPC UA is a report discussion topic; it is not implemented here.

## Ownership (approximately 50:50 effort)

| Area | Lead | Shared responsibilities |
| --- | --- | --- |
| EDA, cleaning, features, ML training/evaluation, prediction API | Haocheng | Contract review and integration |
| Sensor simulator, MQTT, Node-RED, ThingsBoard, dashboard/alerts | Luca | Contract review and integration |
| Integration, tests, report, slides, demo | Both | Balanced contributions and peer review |

## Repository map

- `ml/`: API starter, EDA/training task outline, notebook and model placeholders.
- `iot/`: CSV replay simulator starter and MQTT, Node-RED, ThingsBoard guidance.
- `docs/`: project plan, requirements, data contract, reproducibility and report outline.
- `data/`: provenance instructions and ignored local raw/processed data directories.
- `tests/`: contract, simulator and API starter checks using Python's standard library.

## Run the starter checks on `main`

From the repository root, using Python 3.9 or newer (3.11 is the intended team environment):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m iot.simulator --example
python -m ml.predict_api
```

In another terminal:

```sh
curl http://127.0.0.1:8000/health
curl -i -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json \
  http://127.0.0.1:8000/predict
```

`/health` reports `model_ready: false`; a valid `/predict` request returns **503 MODEL_NOT_READY**. No prediction is fabricated. Invalid input returns 422. The server is a local development scaffold, not a production deployment.

The optional MQTT publisher requires `python -m pip install -r iot/requirements.txt`. ML experiment packages are listed separately in `ml/requirements.txt`; they are not required for the starter checks. See [reproducibility](docs/reproducibility.md) for setup, data acquisition, experiment logging and limitations.

## Working together

Use `feature/ml` for ML, `feature/iot` for IoT and `integration/ml-iot` for joint testing; review changes together before merging. Agree contract changes before modifying either side. Never commit raw data, credentials, local environment files or trained artifacts. `.env.example` documents names only; load real values through the local environment. There is no automatic `.env` loader.

Start with the [project plan](docs/project-plan.md), [requirements](docs/requirements.md), [JSON contract](docs/data-contract.md) and [ML](ml/README.md) / [IoT](iot/README.md) task guides.
