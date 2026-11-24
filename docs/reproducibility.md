# Reproduce the ML pipeline and local API

Run the commands from the repository root on `feature/ml`. The verified
environment is Python 3.11.11 on macOS ARM64. On another platform, use
the same locks and record the platform and any differences in results.

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt
uv pip check
```

The first lock supplies the ML and notebook dependencies. The second
adds the API and test dependencies while preserving the ML versions.
See [ML setup](../ml/README.md) for installation details.

## Verify data and reproduce the results

Download the recorded AI4I 2020 CSV and place it at
`data/raw/ai4i2020.csv`. Confirm its checksum against the
[data acquisition record](data-provenance.md). On macOS, run
`shasum -a 256 data/raw/ai4i2020.csv`. On Linux, use `sha256sum`.

```sh
python -m ml.src.train
python -m ml.run_eda ml/notebooks/EDA.ipynb ml/notebooks/02_preprocessing.ipynb ml/notebooks/03_model_training.ipynb
SMSD_TEST_REAL_MODEL=1 python -m pytest -q
```

Training fits preprocessing and candidates on the training split, then
selects the model and cutoff on validation. The frozen choice is
evaluated on the held-out test split. See the
[experiment report](ml-phase2-results.md) for selection policy and
interpretation, and the [metrics snapshot](ml-phase2-metrics.json) for
the reference results.

Run `python -m pytest -q` for the fixture-based suite without the
dataset or model exports. GitHub Actions runs this default suite.
Set `SMSD_TEST_REAL_MODEL=1` to additionally verify the real CSV and
exported model with its adjacent metadata file.

Compare the dataset and source hashes, split manifests, candidates,
selected cutoff, and test metrics with `ml/reports/phase2/results.json`.
The Git revision records when the run happened and can differ from
the historical snapshot. A repeat run on the verified environment
produced identical model and test score hashes. Binary hashes may
differ on another platform. The model, raw CSV, split indices and
generated reports stay local. Load only model files you generate or
obtain from a trusted collaborator.

## Run the local demo

Use the [API integration guide](api-integration.md) to start FastAPI
and run the HTTP smoke test. The joint MQTT, Node-RED and ThingsBoard
flow has its own setup and verification steps. See the
[IoT instructions](../iot/README.md) and the
[acceptance checklist](requirements.md).

For repeatable demo evidence, record the Git revision, Python and
platform versions, the dataset and model hashes, the commands and
what you observed. Keep setup credentials and raw local logs out of
Git. The synthetic dataset and fixture responses do not establish
industrial reliability.
