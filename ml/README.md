# ML and API — Haocheng

Step 1 + Step 2 now provide a locked Python environment and an executed English
`notebooks/EDA.ipynb`. Only EDA is implemented in this change; no model is trained.
The existing standard-library API remains a contract scaffold and returns 503 for
valid prediction requests until a model is evaluated and integrated.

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
policy must address possible row dependence; no model performance is claimed.

The shared contract's v1 wire format is the implementation baseline. Luca's joint
acceptance is still pending; this change does not claim his approval. No IoT files
are modified. See `docs/step1-step2-validation.md` for the actual run evidence.
