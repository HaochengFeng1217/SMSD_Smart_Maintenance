# Smart Maintenance

<p>
<a href="README.md"><kbd><strong>English</strong></kbd></a>
<a href="README.de.md"><kbd>Deutsch</kbd></a>
<a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

A student project by **Haocheng Feng** and **Luca Siewecke** for *Smart Services und -Devices* at Hochschule Bielefeld. The demo replays AI4I 2020 sensor records and displays model results in ThingsBoard.

**Integration status (9 December 2026).** Local tests, including a fresh-volume rehearsal, confirmed low and high risk predictions, unavailable status for invalid input or API errors, and successful recovery. After 15 seconds without new telemetry, the Node-RED watchdog publishes a stale status once per idle period. Sensor charts show independent replay points from the last five minutes. The dashboard warning card displays the model or service warning. See the [integration test record](docs/integration-validation.md).

## Run the integrated demo

Use the [presentation runbook](docs/demo-runbook.md) for setup, saved flow/dashboard imports, selected low/high CSV samples, invalid input, the freshness transition and recovery. The [IoT setup guide](iot/README.md) documents the digest-pinned services. The [ML-only demo](#run-the-ml-demo) can also be run independently.

## Model results

The selected Random Forest uses the six model inputs plus temperature difference and mechanical power. Model and threshold selection used the validation split. At the selected threshold of **0.23906**, the model achieved the following on the 2,000-row test split.

| Precision | Recall | F1 | Average precision | Failures detected | Missed failures | False alarms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 83.58% | 82.35% | 82.96% | 0.8821 | 56 of 68 | 12 | 11 |

AI4I 2020 is synthetic, and the label indicates failure in the current record. Scores are uncalibrated. See the [experiment report](docs/ml-phase2-results.md) for the split, model comparison and limits on generalization.

## Run the ML demo

The demo uses Python 3.11.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/). From a fresh checkout:

```sh
git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt
```

[Download the CSV](ml/README.md#2-get-the-dataset) to `data/raw/ai4i2020.csv`, then generate the local model and start the API.

```sh
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

In a second terminal at the repository root, activate the same environment and run the demo.

```sh
curl -fsS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4
```

Check for `model_ready: true`. The client sends four dataset records and verifies that the API rejects an invalid request. Open [interactive API documentation](http://127.0.0.1:8000/docs) while the server is running. See the [ML guide](ml/README.md) for tests, notebook execution and artifact handling.

## Architecture and ownership

| Workflow | Path | Owner |
| --- | --- | --- |
| Independent ML demo | AI4I 2020 CSV → HTTP demo client → FastAPI → model score and failure flag | Haocheng |
| Integrated local demo | CSV replay → Mosquitto MQTT → Node-RED → FastAPI → Node-RED → ThingsBoard | Luca (IoT), Haocheng (API) |
| Project delivery | Integration testing, documentation and presentation | Both |

The [v1 JSON contract](docs/data-contract.md) is the interface between the two parts. The [API integration guide](docs/api-integration.md) covers the request and response, units, readiness, errors and Node-RED addressing.

| Path | Contents |
| --- | --- |
| [`ml/`](ml/README.md) | EDA, preprocessing and training notebooks, model export, FastAPI and demo client |
| [`iot/`](iot/README.md) | Docker setup, MQTT replay, Node-RED flow and ThingsBoard dashboard |
| [`tests/`](tests/) | Dataset, model, simulator, contract and API tests |
| [`data/`](data/README.md) | Data placement and provenance |
| [`docs/`](docs/) | [Project plan](docs/project-plan.md), [requirements](docs/requirements.md), and [Luca handoff](docs/luca-handoff.md) |

Develop ML changes on `feature/ml` and review shared contract changes together. Keep raw data, credentials, local environments and trained models out of Git.
