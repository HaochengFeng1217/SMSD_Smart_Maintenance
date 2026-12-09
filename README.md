<p align="center">
  <img src="docs/assets/readme-hero.svg" alt="Smart Maintenance | AI4I 2020 · Machine Learning · IoT" width="960" />
</p>

<p align="center">
  <a href="README.md"><kbd><strong>English</strong></kbd></a> &nbsp; <a href="README.de.md"><kbd>Deutsch</kbd></a> &nbsp; <a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

<p align="center">
  <strong>Machine-failure classification meets a connected maintenance dashboard.</strong><br />
  Haocheng Feng &amp; Luca Siewecke · Hochschule Bielefeld · Smart Services und -Devices
</p>

<p align="center">
  <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md"><strong>▶ Presentation runbook</strong></a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md">Acceptance tests</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md">Model report</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/workflows/ml-checks.yml?query=branch%3Aintegration%2Fml-iot">GitHub Actions</a>
</p>

<p align="center">
  <kbd>Python 3.11.11</kbd> &nbsp; <kbd>scikit-learn</kbd> &nbsp; <kbd>FastAPI</kbd> &nbsp; <kbd>MQTT</kbd> &nbsp; <kbd>Node-RED</kbd> &nbsp; <kbd>ThingsBoard</kbd>
</p>

> [!IMPORTANT]
> **Presentation branch:** [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot) (14 December 2026). This `main` branch is the original project scaffold; use the integration branch for the runnable prototype.

## Overview

Smart Maintenance is a two-person university project. It replays synthetic AI4I 2020 machine observations, uses a trained classifier to flag current-record failures and forwards prediction status and sensor readings to an IoT dashboard.

- **Machine learning:** executed EDA, leakage-safe preprocessing, feature engineering, Random Forest and Logistic Regression comparison, saved pipeline and FastAPI inference.
- **IoT:** Python CSV replay, Mosquitto MQTT, Node-RED orchestration and ThingsBoard sensor/risk dashboard.
- **Resilience:** validation errors, service outages, duplicate messages and stale telemetry are handled explicitly; a failed prediction is never reported as low risk.

## System architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="AI4I CSV replay → Mosquitto MQTT → Node-RED → FastAPI model → Node-RED → ThingsBoard" width="960" />
</p>

The shared v1 JSON contract defines six predictors plus device and emission-time metadata; units are Kelvin, rpm, Nm and min. Node-RED sends the payload to FastAPI, then maps the response to ThingsBoard telemetry. The ML-only demo bypasses the MQTT stack.

[Sensor contract](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/data-contract.md) · [API integration guide](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/api-integration.md) · [IoT setup](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/iot/README.md)

## Model performance

**10,000 records · 339 failures (3.39%) · 60/20/20 stratified split (seed 42).** The selected unweighted Random Forest uses the six inputs plus temperature difference and mechanical power. The threshold **0.23906** was selected using validation data, never the held-out test set.

<p align="center">
  <img src="docs/assets/model-evaluation.svg" alt="Held-out 2000 records: F1 82.96%, precision 83.58%, recall 82.35%, average precision 0.8821; confusion matrix TN 1921, FP 11, FN 12, TP 56." width="960" />
</p>

**Held-out test set (n = 2,000):** Precision **83.58%** · Recall **82.35%** · F1 **82.96%** · AP **0.8821**. Of 68 actual failures, 56 were detected and 12 missed; there were 11 false alarms.

**[Read the experiment, confusion matrix and limitations →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md)**

**Notebooks:** [Exploratory data analysis](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/EDA.ipynb) · [Preprocessing](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/02_preprocessing.ipynb) · [Model training](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/03_model_training.ipynb)

## Live demo scenarios

<p align="center">
  <img src="docs/assets/dashboard-preview.png" alt="Actual ThingsBoard screenshot: ok prediction, high risk, model warning and replay charts for torque, tool wear and temperature" width="960" /><br />
  <sub>Actual local ThingsBoard dashboard, 9 December 2026 · high-risk CSV replay (position 50) · cropped preview using independent synthetic records.</sub>
</p>

The following cases were observed in the local final acceptance test. Example model scores are uncalibrated classifier outputs, not operational failure probabilities.

| Scenario | Prediction status / risk | Observed behavior |
| --- | --- | --- |
| CSV position 0 | `ok` / `low` | Score 0; sensor update |
| CSV position 50 | `ok` / `high` | Score 0.95736; model warning |
| Negative torque | `unavailable` / `unavailable` | HTTP 422; invalid measurement not stored |
| No accepted sample for ≥15 s | `stale` / `stale` | Status-only update; old measurement timestamps unchanged |
| Fresh record after recovery | `ok` / `high` | New model prediction restored |

## Run the project

Clone the verified integration branch (not the starter scaffold):

```sh
git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
```

Follow the step-by-step presentation runbook for Docker, ThingsBoard device binding, Node-RED flow import and dashboard import. The ML-only demo can also run without Docker.

**[Presentation runbook →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md)**

The integration README contains the working dependency and inference commands. The runbook includes the complete setup, rehearsal, fallback and shutdown instructions.

**[Open the integration README →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/README.md)**

## Explore the repository

| Area | Location | What you will find |
| --- | --- | --- |
| Data science | [`ml/notebooks`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/ml/notebooks) | Executed EDA, preprocessing and training notebooks |
| Model & API | [`ml/README.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/README.md) | Reproduction, saved pipeline and prediction service |
| IoT | [`iot/README.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/iot/README.md) | MQTT replay, pinned Docker services, Node-RED and ThingsBoard |
| Tests | [`tests`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/tests) | Dataset, simulator, model, contract and API checks |
| Documentation | [`docs`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/docs) | Architecture, requirements, verification and presentation guides |
| Data provenance | [`docs/data-provenance.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/data-provenance.md) | Dataset source, SHA-256 and original license |

## Team & responsibilities

| Owner | Primary contribution |
| --- | --- |
| Haocheng Feng | EDA, preprocessing, feature engineering, machine learning and FastAPI |
| Luca Siewecke | Sensor replay, MQTT, Node-RED and ThingsBoard dashboard |
| Both | Integration, testing, documentation and presentation |

Development branches: [`feature/ml`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/ml) · [`feature/iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/iot) · [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot). Shared contract changes are reviewed together.

## Verification & scope

**9 December 2026 — verified on a local Apple Silicon Mac.** Full live MQTT/API/ThingsBoard tests also covered malformed JSON, duplicates, API outage, an approximately five-second request timeout, broker disconnect and recovery. A clean setup with new Docker volumes, a new device and a new locked Python environment passed.

| Check | Result |
| --- | --- |
| Python test suite (real artifact) | **51 passed** |
| Node-RED flow suite | **20/20 passed** |
| GitHub Actions (validated run) | **50 passed**, 1 intentionally skipped (local artifacts not present); flow checks passed |

[Final acceptance evidence](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md) · [Validated CI run](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/runs/48184575057) · [Acceptance checklist](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/requirements.md) · [AI assistance record](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ai-assistance.md)

> [!NOTE]
> **Scope.** This is a local, single-device student prototype using independent synthetic records; it is not a real machine time series, production alarm system, remaining-useful-life estimate or calibrated probability. The freshness watchdog requires working Node-RED and ThingsBoard. Actual presentation-machine rehearsal and formal course deliverables still need confirmation. Raw data, local model files, credentials and environments stay out of Git. OPC UA is discussion context, not implemented.

<details>
<summary><b>Starter scaffold on main (reference only)</b></summary>

The original scaffold is preserved for development history. Its service intentionally reports `model_ready: false` and returns `503 MODEL_NOT_READY` for valid requests; it does not run the trained model.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m iot.simulator --example
python -m ml.predict_api
```

```sh
curl -fsS http://127.0.0.1:8000/health
curl -i -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json \
  http://127.0.0.1:8000/predict
```

Use Python 3.9 or newer for these starter-only commands. Invalid input returns HTTP 422. The optional MQTT publisher requires `python -m pip install -r iot/requirements.txt`. `.env.example` documents variable names; the scaffold does not load `.env` automatically.

[ML starter](ml/README.md) · [IoT starter](iot/README.md) · [Project plan](docs/project-plan.md) · [Reproducibility](docs/reproducibility.md)

</details>

---

<p align="center"><sub>Built for Smart Services und -Devices · Hochschule Bielefeld</sub></p>
