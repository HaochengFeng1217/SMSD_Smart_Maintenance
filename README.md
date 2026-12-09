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
  <a href="docs/demo-runbook.md"><strong>▶ Presentation runbook</strong></a> &nbsp;·&nbsp; <a href="docs/integration-validation.md">Acceptance tests</a> &nbsp;·&nbsp; <a href="docs/ml-phase2-results.md">Model report</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/workflows/ml-checks.yml?query=branch%3Aintegration%2Fml-iot">GitHub Actions</a>
</p>

<p align="center">
  <kbd>Python 3.11.11</kbd> &nbsp; <kbd>scikit-learn</kbd> &nbsp; <kbd>FastAPI</kbd> &nbsp; <kbd>MQTT</kbd> &nbsp; <kbd>Node-RED</kbd> &nbsp; <kbd>ThingsBoard</kbd>
</p>

> [!IMPORTANT]
> **Presentation prototype · 9 December 2026.** The integrated system passed local end-to-end and clean-volume tests. Rehearsal on the actual presentation computer remains pending.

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

[Sensor contract](docs/data-contract.md) · [API integration guide](docs/api-integration.md) · [IoT setup](iot/README.md)

## Model performance

**10,000 records · 339 failures (3.39%) · 60/20/20 stratified split (seed 42).** The selected unweighted Random Forest uses the six inputs plus temperature difference and mechanical power. The threshold **0.23906** was selected using validation data, never the held-out test set.

<p align="center">
  <img src="docs/assets/model-evaluation.svg" alt="Held-out 2000 records: F1 82.96%, precision 83.58%, recall 82.35%, average precision 0.8821; confusion matrix TN 1921, FP 11, FN 12, TP 56." width="960" />
</p>

**Held-out test set (n = 2,000):** Precision **83.58%** · Recall **82.35%** · F1 **82.96%** · AP **0.8821**. Of 68 actual failures, 56 were detected and 12 missed; there were 11 false alarms.

**[Read the experiment, confusion matrix and limitations →](docs/ml-phase2-results.md)**

**Notebooks:** [Exploratory data analysis](ml/notebooks/EDA.ipynb) · [Preprocessing](ml/notebooks/02_preprocessing.ipynb) · [Model training](ml/notebooks/03_model_training.ipynb)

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

**[Presentation runbook →](docs/demo-runbook.md)**

**1. Prepare Python** — Python 3.11.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt -r iot/requirements.txt
uv pip check
```

**2. Prepare the data and model** — [Download the original CSV](ml/README.md#2-get-the-dataset) as `data/raw/ai4i2020.csv`. Reuse the verified local model and matching metadata if present; otherwise train from the original CSV. Start FastAPI in Terminal A.

```sh
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

**3. Verify inference** — in Terminal B at the repository root, activate `.venv` and run:

```sh
curl -fsS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4
```

Health must report `model_ready: true`. The independent client sends actual dataset records and checks invalid-input handling. With the API running, open [interactive API docs](http://127.0.0.1:8000/docs).

**4. Integrated demo** — configure and start the services exactly as described in the [presentation runbook](docs/demo-runbook.md). Once the broker, imported flow, dashboard and API are ready, publish the curated sequence from Terminal B:

```sh
python -m iot.demo_replay --case sequence --include-invalid --delay 4 --idle-seconds 20 --publish
```

The local dashboard shows risk/warnings, and the replay pauses 20 seconds to exercise freshness. For presenter-controlled single cases, recovery or shutdown, use the runbook.

## Explore the repository

| Area | Location | What you will find |
| --- | --- | --- |
| Data science | [`ml/notebooks`](ml/notebooks) | Executed EDA, preprocessing and training notebooks |
| Model & API | [`ml/README.md`](ml/README.md) | Reproduction, saved pipeline and prediction service |
| IoT | [`iot/README.md`](iot/README.md) | MQTT replay, pinned Docker services, Node-RED and ThingsBoard |
| Tests | [`tests`](tests) | Dataset, simulator, model, contract and API checks |
| Documentation | [`docs`](docs) | Architecture, requirements, verification and presentation guides |
| Data provenance | [`docs/data-provenance.md`](docs/data-provenance.md) | Dataset source, SHA-256 and original license |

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

[Final acceptance evidence](docs/integration-validation.md) · [Validated CI run](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/runs/48184575057) · [Acceptance checklist](docs/requirements.md) · [AI assistance record](docs/ai-assistance.md)

> [!NOTE]
> **Scope.** This is a local, single-device student prototype using independent synthetic records; it is not a real machine time series, production alarm system, remaining-useful-life estimate or calibrated probability. The freshness watchdog requires working Node-RED and ThingsBoard. Actual presentation-machine rehearsal and formal course deliverables still need confirmation. Raw data, local model files, credentials and environments stay out of Git. OPC UA is discussion context, not implemented.

---

<p align="center"><sub>Built for Smart Services und -Devices · Hochschule Bielefeld</sub></p>
