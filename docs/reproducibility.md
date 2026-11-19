# Reproducibility

## Starter checks

Use the README commands from the repository root. The default starter uses only the Python standard library. Intended shared environment: Python 3.11; code is compatible with 3.9+. Capture `python --version`, OS and Git commit with each run. `.env.example` is documentation only: export values manually; never paste credentials into a shell history or commit them.

Optional environments:

```sh
python -m pip install -r ml/requirements.txt
# Or, for MQTT publishing only:
python -m pip install -r iot/requirements.txt
python -m pip freeze > work-environment.local.txt
```

The checked-in package pins are an initial experiment baseline, not a fully resolved lockfile. Optional ML/MQTT dependencies and external platforms must be installed and validated by their owners. Keep the local freeze outside commits until reviewed; record transitive dependency versions and platform/container image digests for the actual demo. No broker, Node-RED or ThingsBoard install is bundled here.

## Data and experiments

The PDF names the [Kaggle AI4I mirror](https://www.kaggle.com/datasets/stephanmatzka/predictive-maintenance-dataset-ai4i-2020). Acquire that course-planned copy or the official UCI record (`https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset`) or the course-approved mirror. Read its license/description first. Place the CSV at `data/raw/ai4i2020.csv`; record exact download URL, license, date and SHA-256 in a reviewed provenance note. This starter does not download data or assert the license. Use `shasum -a 256 data/raw/ai4i2020.csv` on macOS or `sha256sum` on Linux.

Set and record split/model random seeds (initial proposed seed 42), row indices/split policy, feature mapping and package versions. Fit preprocessing only on training data; tune on validation data; evaluate the held-out test once. Record class balance and threshold/calibration decisions. Store artifacts under ignored `ml/models/`, summaries under `ml/reports/` locally; commit reviewed text results only when actually produced. Persist preprocessing and model together and verify loaded inference against the same contract. Never deserialize untrusted pickle/joblib files.

## Local replay

```sh
python -m iot.simulator --csv data/raw/ai4i2020.csv --limit 3
# After configuring a local broker and installing iot requirements:
python -m iot.simulator --csv data/raw/ai4i2020.csv --limit 3 --publish
```

Default mode prints validated JSON without network publishing. `--example` emits a hand-written fixture. `--publish` uses environment variables documented in `.env.example`; the starter supports local development MQTT only. Add and test TLS/auth/reconnect behavior before remote deployment. Capture broker, Node-RED, installed node and ThingsBoard versions; document import steps and redact exports.

## Completion evidence

Run unit tests and HTTP checks, then record real end-to-end runs and failure recovery. Starter tests cannot validate ML quality, transport reliability or dashboards. Document limitations, AI assistance and any deviations from the original plan. Never report fixture outputs as measured results.

## Step 1/2 validated environment

For ML EDA, the authoritative setup and execution commands are now in
`ml/README.md`. Use Python 3.11.11 and `ml/requirements.lock.txt` rather than
installing only the earlier direct pins. The raw acquisition is recorded in
`docs/data-provenance.md`; `ml/notebooks/EDA.ipynb` contains executed outputs.
No modeling, data splitting or evaluation is included in Step 1/2.
