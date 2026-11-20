# ML and API — Haocheng

Steps 1–5 now provide the locked environment, executed English EDA/preprocessing/model
notebooks, reusable training/inference code and a locally exported threshold-aware model.
Measured comparisons and limitations are in [Phase 2 results](../docs/ml-phase2-results.md).
Phase 3 adds the real FastAPI service at `ml.api:app`. The existing standard-library
`ml.predict_api` remains a historical scaffold and still returns 503. Use the FastAPI
entry point for actual model predictions; see [integration guide](../docs/api-integration.md).

## 1. Branch and environment

From the repository root, use the existing `feature/ml` branch. Do not recreate it
or reset it if it already exists. On a fresh clone:

```sh
git fetch origin
git switch --track origin/feature/ml
```

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if needed, then:

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
uv pip sync --python .venv/bin/python ml/requirements.lock.txt
source .venv/bin/activate
uv pip check --python .venv/bin/python
```

`.python-version` fixes the interpreter. `requirements.txt` records direct
requirements; `requirements.lock.txt` pins the full resolved dependency graph
with platform markers (Python 3.11). The validated platform is macOS ARM64;
other platforms are resolved but not execution-tested. No global Python or
Luca environment needs to change. Windows activation: `.venv\Scripts\activate`.
On systems without uv, create a Python 3.11.11 venv and run
`python -m pip install -r ml/requirements.lock.txt`.

Only intentionally regenerate the lock when changing dependencies:

```sh
uv pip compile --python-version 3.11 --universal ml/requirements.txt -o ml/requirements.lock.txt
```

## 2. Acquire the real Kaggle CSV

The CSV is intentionally ignored by Git. Obtain the requested
[Kaggle AI4I 2020 dataset](https://www.kaggle.com/datasets/stephanmatzka/predictive-maintenance-dataset-ai4i-2020),
extract `ai4i2020.csv` and place it at `data/raw/ai4i2020.csv`.
A public download succeeded during this run:

```sh
curl -fL 'https://www.kaggle.com/api/v1/datasets/download/stephanmatzka/predictive-maintenance-dataset-ai4i-2020' -o /tmp/smsd-ai4i.zip
unzip -n /tmp/smsd-ai4i.zip ai4i2020.csv -d data/raw
shasum -a 256 data/raw/ai4i2020.csv
```

If access requires login, sign in to Kaggle and use its Download button. Do not
commit credentials or raw data. Record changed source/checksum details in
`docs/data-provenance.md`; the notebook prints the checksum it actually uses.
Missing files cause a clear error; no synthetic replacement is generated.
An alternative local file can be selected with `AI4I_CSV=/absolute/path/to/file.csv`.

## 3. Run and inspect EDA

```sh
python -m unittest discover -s tests -v
python -m ml.run_eda
python -m jupyterlab ml/notebooks/EDA.ipynb
```

The runner executes every cell with the invoking Python interpreter, validates
the notebook format and saves outputs only after successful execution. It does
not train, publish MQTT data or call a model. It can run from any working directory.
For interactive edits, launch JupyterLab from this activated environment and
verify the first cell reports Python 3.11.11.

The notebook reports shape, schema/dtypes, missingness, several definitions of
duplicates, sensor summary statistics, class counts/percentages, sensor histograms,
class box plots, sensor correlations and a speed/torque scatter plot. It validates
all loaded records against Luca's existing simulator and JSON schema.

`Machine failure` is the target. `ml/eda.py` selects exactly `Type` and five sensor
inputs, excluding `UDI`, `Product ID`, all five failure flags, the target and any
future extra columns. See `docs/data-contract.md` for Kelvin, rpm, Nm and min.
No imputation, resampling or encoding is fitted in this scope. Later balancing
must occur only within training folds, preserving evaluation prevalence. Split
policy must address possible row dependence. The EDA makes no model-performance claim;
Phase 2 measurements are documented below.

The shared contract's v1 wire format is the implementation baseline. Luca's joint
acceptance is still pending; this change does not claim his approval. No IoT files
are modified. See `docs/step1-step2-validation.md` for the actual run evidence.

## 4. Train, select and export (Phase 2)

The environment and original CSV above are unchanged. Run from the repository root:

```sh
python -m ml.src.train
python -m unittest discover -s tests -v
python -m ml.run_eda ml/notebooks/EDA.ipynb ml/notebooks/02_preprocessing.ipynb ml/notebooks/03_model_training.ipynb
python -m ml.src.predict --input docs/contracts/examples/sensor-input.json
```

The trainer fits nine configurations on 6,000 rows, compares only the 2,000 validation
rows, freezes the model/threshold, then evaluates the single winner on 2,000 test rows.
Fixed seed: 42. Policy: maximize validation F2 subject to precision >= 0.50 and positive
recall. This is an experimental tradeoff, not a validated operational cost constraint.
No preprocessing is fitted on validation/test and no train+validation refit changes the
model under the chosen threshold. No resampling, lag features or reliable timestamps
are assumed. See `02_preprocessing.ipynb` for all cleaning and encoding decisions.

Artifacts generated locally (ignored by Git):

- `ml/models/phase2_pipeline.joblib`: full training-fitted pipeline inside a threshold-aware
  `FailureRiskModel`; `.predict` applies the frozen threshold, `.predict_proba` returns scores.
- `ml/models/phase2_pipeline.metadata.json`: model identity, units, threshold, measured results and hashes.
- `ml/reports/phase2/results.json`: full metrics at chosen thresholds and at 0.5, source/data checksums.
- `ml/reports/phase2/split_indices.json`: exact zero-based row memberships.
- `ml/reports/phase2/test_predictions.npz`: frozen test labels/scores for result plots.

The training notebook verifies these generated files and source/data hashes rather than
silently retraining when opened. Run the trainer first on fresh clones. The checked-in
`docs/ml-phase2-metrics.json` is a reviewed snapshot of the measured run. Source hashes
identify the uncommitted implementation at experiment time; Git HEAD records its base.

Optional deterministic reproduction check (no candidate/threshold changes):

```sh
python -m ml.src.train --run-dir ml/reports/reproduction --model ml/models/reproduction_pipeline.joblib
python -c "import json; from pathlib import Path; a=json.loads(Path('ml/reports/phase2/results.json').read_text()); b=json.loads(Path('ml/reports/reproduction/results.json').read_text()); assert a == b; print('Identical experiment results, model hash and score hash')"
```

Two runs were identical on the validated macOS ARM64 environment. Git commit identity
in the JSON will naturally differ if rerunning from a later commit; compare data/source
hashes, candidates, splits, test metrics and score hashes when reproducing across commits.
Binary hashes can also vary across library/platform versions. Use the locked environment.

`ml.src.predict.sensor_frame` validates the existing v1 JSON and maps only the six
sensor inputs with unchanged Kelvin/rpm/Nm/min units. `device_id`/`timestamp_utc` never
enter the model. The CLI uses a hand-written input fixture as an inference smoke check;
its output is not a final HTTP response and does not implement risk bands or warnings.
Only load your own trusted joblib artifacts with the checked-in code and locked libraries.

Scores are uncalibrated classifier outputs, not real-world failure probabilities.
The source is synthetic and labels current-record failure; no forecasting horizon is
validated. Full-file EDA and potential generated dependencies limit generalization claims.
The existing HTTP scaffold and Luca's IoT implementation remain unchanged. Next work is
a separate FastAPI adapter, explicit risk/warning policy and Node-RED integration tests.

## 5. FastAPI and independent ML demo (Phase 3)

After installing the ML environment above:

```sh
uv pip install --python .venv/bin/python -r ml/requirements-api.lock.txt
source .venv/bin/activate
# Only if the ignored model and metadata do not exist:
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

In a second activated terminal at repository root:

```sh
curl -sS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4 --delay 0.2
python -m pytest -q
```

Training notebooks need not run to load an existing trusted artifact. Missing or
incompatible model/metadata files produce unavailable health and 503 predictions.
The API loads once per process; restart after changing artifacts. The local client
uses real CSV samples and verifies an invalid request; it is independent ML testing,
not Luca's IoT implementation or a chronological sensor stream. The five output
fields and eight unit-labelled input fields remain unchanged. Scores and risk bands
are not calibrated real-world probabilities. Full installation, curl, error handling,
Node-RED host/Docker addressing and limitations: `docs/api-integration.md`.
Actual Phase 3 verification: `docs/phase3-validation.md`.
