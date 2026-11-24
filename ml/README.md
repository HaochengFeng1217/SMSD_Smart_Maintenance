# ML and prediction API

Haocheng owns data exploration, model training, evaluation and the FastAPI service on `feature/ml`. The service loads a locally generated pipeline that includes feature engineering, preprocessing, the classifier and its decision threshold. The [experiment report](../docs/ml-phase2-results.md) explains the model selection and measured results. The [integration guide](../docs/api-integration.md) documents the v1 interface for Luca.

## 1. Set up Python

From the repository root on `feature/ml`, use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the locked ML and API dependencies.

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt
uv pip check
```

Activate on Windows PowerShell with `.venv\Scripts\Activate.ps1`. The API lock adds FastAPI, Uvicorn and test tools to the ML environment. Apply it with `uv pip install` after syncing the ML lock. With an existing Python 3.11.11 virtual environment, you can also use `python -m pip install -r ml/requirements.lock.txt -r ml/requirements-api.lock.txt`.

`.python-version` pins Python. The two lockfiles record resolved versions with platform markers. macOS ARM64 was used for the recorded ML experiment. Regenerate the lockfiles only when changing dependencies.

```sh
uv pip compile --python-version 3.11 --universal ml/requirements.txt -o ml/requirements.lock.txt
uv pip compile --python-version 3.11 --universal ml/requirements-api.txt -o ml/requirements-api.lock.txt
```

## 2. Get the dataset

Download [AI4I 2020 from Kaggle](https://www.kaggle.com/datasets/stephanmatzka/predictive-maintenance-dataset-ai4i-2020), extract `ai4i2020.csv` and save it under `data/raw/`. The recorded public download used the following commands.

```sh
curl -fL 'https://www.kaggle.com/api/v1/datasets/download/stephanmatzka/predictive-maintenance-dataset-ai4i-2020' -o /tmp/smsd-ai4i.zip
unzip -n /tmp/smsd-ai4i.zip ai4i2020.csv -d data/raw
shasum -a 256 data/raw/ai4i2020.csv
```

If the download requires a login, use the Download button on Kaggle. Compare the file checksum with the [data provenance record](../docs/data-provenance.md). Git ignores the local CSV.

## 3. Train and inspect results

```sh
python -m ml.src.train
python -m ml.run_eda ml/notebooks/EDA.ipynb ml/notebooks/02_preprocessing.ipynb ml/notebooks/03_model_training.ipynb
```

The trainer fits nine candidates on 6,000 stratified training rows. It selects the model and threshold on 2,000 validation rows, then evaluates the selected pipeline on 2,000 test rows. Fixed seed 42 controls the split. Selection maximizes validation F2 among candidates with precision of at least 0.50 and positive recall. The precision floor was an experiment design choice.

| Notebook | Contents |
| --- | --- |
| [EDA](notebooks/EDA.ipynb) | Schema, missingness, duplicates, class balance, sensor distributions and contract checks |
| [Preprocessing](notebooks/02_preprocessing.ipynb) | Feature allowlist, data split and fitted transformations |
| [Training and results](notebooks/03_model_training.ipynb) | Validation comparison, test-set results and model reload verification |

The model uses `Type` and five numerical sensor values in Kelvin, rpm, Nm and minutes. It computes temperature difference and mechanical power from those inputs. The feature allowlist excludes identifiers, failure flags, the target and transport metadata. Preprocessing is fitted on the training split. The test set retains its original class distribution.

Run `python -m ml.run_eda` for EDA alone. The notebook runner uses the current Python interpreter and saves each notebook after successful execution. Use `python -m jupyterlab` to explore the notebooks interactively. Training must precede execution of the results notebook, which verifies the existing local artifacts and source hashes.

| Local output | Purpose |
| --- | --- |
| `ml/models/phase2_pipeline.joblib` | Pipeline and frozen threshold |
| `ml/models/phase2_pipeline.metadata.json` | Model version, units, metrics, dependencies and checksums |
| `ml/reports/phase2/results.json` | Dataset and source hashes, validation metrics and held-out evaluation |
| `ml/reports/phase2/split_indices.json` | Zero-based row memberships for each split |
| `ml/reports/phase2/test_predictions.npz` | Frozen test labels and scores for plots |

The [checked-in metrics](../docs/ml-phase2-metrics.json) record the reported experiment. When reproducing it from another commit, compare the dataset and source hashes, splits, candidates, test metrics and score hash. The base Git commit changes with the checkout. Binary model hashes can vary by platform or library version.

For reproduction runs, write the outputs to separate paths.

```sh
python -m ml.src.train --run-dir ml/reports/reproduction --model ml/models/reproduction_pipeline.joblib
```

## 4. Serve and test

With the trusted model and metadata generated, start the API. Existing artifacts can be loaded on startup without rerunning training.

```sh
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

Run the demo from the repository root in a second activated terminal.

```sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json
python -m ml.demo_client --limit 4 --delay 0.2
```

Check `model_ready: true` before requesting predictions. The CSV demo prints the submitted sensor data and real responses, then verifies the expected 422 for invalid torque. Use `python -m ml.demo_client --fixture` to send the labelled contract example when you have a running model but no local CSV. Replay timestamps record when the request payloads were prepared. Scores describe current-record failure signals in synthetic data and are uncalibrated. See [risk bands and API errors](../docs/api-integration.md#actual-response-and-score-policy).

```sh
python -m pytest -q
SMSD_TEST_REAL_MODEL=1 python -m pytest -q
```

The default tests use fitted test fixtures and run without a downloaded CSV or generated model. The opt-in test also verifies the locally generated model and requires the original CSV. Both use in-process API tests, so you can run them independently of the demo server. GitHub Actions runs the default suite on `feature/ml` pushes and pull requests into `main`. `python -m ml.src.predict --input docs/contracts/examples/sensor-input.json` checks a saved model directly without HTTP.

Load only trusted joblib artifacts. The API checks the model against its adjacent metadata and reports unavailable when loading fails. Restart the service after replacing an artifact. The old `python -m ml.predict_api` entry point is a legacy contract scaffold and returns 503 for valid prediction requests. Use the Uvicorn command above for the live model.

The [Phase 3 verification record](../docs/phase3-validation.md) contains the recorded demo and API evidence. The [Luca handoff](../docs/luca-handoff.md) covers the remaining IoT integration.
