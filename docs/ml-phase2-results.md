# Phase 2 — Machine learning results

20 November 2026 · Owner: Haocheng Feng · Branch: `feature/ml`.

## Inspection and completion

Inspected the current remote before changes. `feature/ml` was at `ae0326b30895e5e056148eaf090a004664c64ee4`;
`main` remained `d172bf51b9f47fc5934a2484920ca616fee7be57`. No intervening work was present.
Reviewed all existing ML code, notebooks, lock/configuration and documentation. Re-executed
the existing EDA before modifications: Step 1/2 were valid. No preprocessing/training
implementation or model existed. The existing EDA filename and implementation were preserved.

Implemented Steps 3–5, reusable physical feature engineering, nine model configurations,
validation-only selection and threshold tuning, frozen test evaluation, full pipeline export,
reload checks, notebook evidence and tests. No API implementation, merge or IoT changes.

## Data and preprocessing

Actual source: requested Kaggle AI4I 2020 CSV, unchanged, 10,000 rows × 14 columns.
SHA-256: `dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e`.
Failure count: 339 (3.39%); non-failure count: 9,661 (96.61%). Missing values,
full-row duplicates, six-predictor duplicates and contract-domain violations: all zero.
No rows removed, no clipping, no balancing of evaluation subsets, no raw data committed.

Target: `Machine failure`. Inputs: `Type` (L/M/H), air/process temperatures (Kelvin),
rotational speed (rpm), torque (Nm), tool wear (min). Identifiers `UDI`, `Product ID`,
all failure flags `TWF/HDF/PWF/OSF/RNF`, target and device/time metadata are excluded
by an allowlist. `Type` uses mode imputation + one-hot encoding; numeric features use
median imputation + StandardScaler. All fitted transformations are trained only on training rows.
No missing values required actual imputation in this run. Valid sensor extremes are retained.
Repeated feature vectors in future source files cause an explicit grouping-policy error.

Split: seed 42, stratified 60/20/20 (first test_size=0.20, then validation=0.25 of the remainder).
Training: 6,000 rows / 203 failures; validation: 2,000 / 68; test: 2,000 / 68.
Exact index membership is stored locally under `ml/reports/phase2/split_indices.json`;
its per-subset hashes are in the checked-in `ml-phase2-metrics.json`.
No row-order timestamps, lag features or time-window labels were created.

## Feature and imbalance experiment

Base: six agreed inputs. Derived variant adds process-minus-air temperature (K), and
mechanical power = torque × rpm × 2π/60 (W). These are stateless current-input features.
Both model families compare base/derived inputs with/without `class_weight="balanced"`.
No oversampling is used. Balanced class weights are calculated by sklearn from training labels.

DummyClassifier uses strategy=prior. Logistic Regression: C=1, lbfgs, max_iter=3000.
Random Forest: 300 trees, min_samples_leaf=2, max_features=sqrt, n_jobs=1.
All seeded estimators use 42; remaining defaults are from sklearn 1.5.2.
No broad hyperparameter optimization was performed.

## Validation comparison (model selection only)

Predeclared engineering objective: maximize validation F2 subject to precision ≥ 0.50
and positive recall. F2 favors recall; the precision floor represents an experimental false-alarm
constraint, not an agreed real-world cost/safety requirement. Candidate thresholds are the
observed validation precision-recall thresholds. Ties: precision, then AP, then candidate name.
Within a model, equal F2/precision thresholds choose the larger threshold.
The Dummy baseline cannot meet the precision floor and stays at threshold 0.5.
The JSON additionally retains every candidate's default-threshold (0.5) metrics and confusion counts.

| Candidate | Threshold | Precision | Recall | F1 | F2 | Balanced accuracy | AP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dummy_prior | 0.5000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.0340 |
| logistic_regression__base__unweighted | 0.2890 | 0.5227 | 0.3382 | 0.4107 | 0.3639 | 0.6637 | 0.4054 |
| logistic_regression__base__balanced | 0.9425 | 0.5769 | 0.2206 | 0.3191 | 0.2517 | 0.6074 | 0.3680 |
| logistic_regression__derived__unweighted | 0.2399 | 0.5000 | 0.4706 | 0.4848 | 0.4762 | 0.7270 | 0.4693 |
| logistic_regression__derived__balanced | 0.9277 | 0.5091 | 0.4118 | 0.4553 | 0.4281 | 0.6989 | 0.4509 |
| random_forest__base__unweighted | 0.2705 | 0.6667 | 0.7353 | 0.6993 | 0.7205 | 0.8612 | 0.7733 |
| random_forest__base__balanced | 0.3225 | 0.5326 | 0.7206 | 0.6125 | 0.6731 | 0.8492 | 0.6977 |
| random_forest__derived__unweighted | 0.2391 | 0.7941 | 0.7941 | 0.7941 | 0.7941 | 0.8934 | 0.8578 |
| random_forest__derived__balanced | 0.3530 | 0.8667 | 0.7647 | 0.8125 | 0.7831 | 0.8803 | 0.8358 |

AP is non-interpolated average precision, the primary threshold-free PR summary.
Trapezoidal PR-AUC is separately stored in JSON. For the constant Dummy score,
trapezoidal interpolation gives 0.517 although AP is 0.034: this is an interpolation
artifact, not useful ranking performance. Do not substitute trapezoidal area for AP.
See [sklearn average_precision_score](https://scikit-learn.org/1.5/modules/generated/sklearn.metrics.average_precision_score.html).

## Model selection

Selected: **Random Forest + temperature difference + mechanical power, unweighted**.
It has the highest eligible validation F2 (0.7941). The weighted derived forest has
higher precision but lower recall/F2. Unweighted derived features raise validation AP
from 0.7733 to 0.8578 for RF and 0.4054 to 0.4693 for Logistic Regression.
Class weighting did not improve the winning criterion in this experiment; it is not assumed
beneficial merely because labels are imbalanced.

Frozen threshold: **0.23905555555555555**. No train+validation refit was made,
so the model underlying the selected threshold is unchanged. The test set did not enter
model or threshold selection. Only the frozen winner was evaluated; other models have
validation results, not manufactured test comparisons.

## Frozen winner: final test results

| Metric | Measured value |
| --- | ---: |
| precision | 0.835821 |
| recall | 0.823529 |
| f1 | 0.829630 |
| f2 | 0.825959 |
| balanced_accuracy | 0.908918 |
| average_precision | 0.882094 |
| pr_auc_trapezoid | 0.882320 |

Confusion matrix, rows observed [0,1], columns predicted [0,1]: `[[1921, 11], [12, 56]]`.
68 failures: 56 detected, 12 missed. Of 1,932 non-failure rows, 11 are false alarms
(false-positive rate 0.5694%). False negatives may delay action; false positives may
cause unnecessary inspection, downtime and alert fatigue. No operational costs were measured.

## Export and reproduction evidence

- `ml/models/phase2_pipeline.joblib`: full fitted feature engineering, ColumnTransformer and
  classifier inside a threshold-aware `FailureRiskModel`; `.predict` applies the saved threshold.
- `ml/models/phase2_pipeline.metadata.json`: model/version, units, threshold, metrics and checksums.
- The model and raw CSV stay local and ignored; fresh clones regenerate them using `python -m ml.src.train`.
- Reloaded scores and predictions match all 2,000 frozen test records exactly.
- Repeated the complete experiment without changing any candidate, parameter, split or policy:
  both full result JSONs, model hashes and test-score hashes match exactly. The second test
  calculation is a deterministic reproduction check, not a new model-selection round.
- Both runs used macOS ARM64, Python 3.11.11, the unchanged locked environment. Other platforms
  are not execution-validated. The JSON records packages and implementation-file hashes.
- All 15 unit tests pass. Existing API/contract tests are preserved. All three notebooks are executed
  and format-validated; figures are embedded. The reusable runner uses the invoking interpreter.

Model SHA-256: `dadf1fb435e2b854b87c6ddf232e5630b14918523e56b48adfc8549ec5010ccb`.
No raw data, credentials, models or cache directories are staged. Luca's `iot/` implementation,
the JSON schemas and the HTTP scaffold are unchanged by Phase 2.

## Limitations and outstanding work

The test contains only 68 failures. Validation threshold/model selection across nine candidates
can be optimistic; no uncertainty interval or external evaluation is claimed. Prior full-file
EDA means this is not a fully untouched descriptive holdout, although test data are excluded
from training and selection. Random-walk generation may create dependence across the random
split; no reliable real-world timestamps exist. Row order was not used as time.

The synthetic generator partially uses physical quantities captured by derived features.
Good performance here cannot establish factory reliability. `Machine failure` describes
current-record failure, not future failure time or remaining useful life. The classifier
score is uncalibrated and is not a real-world failure probability. There is no established
risk-band mapping, operational alarm-cost target or safety guarantee. Luca's v1 acceptance
is still not recorded. No MQTT/Node-RED/ThingsBoard deployment was tested in this phase.

Next: implement a separate FastAPI adapter around the trusted saved wrapper, preserve the
existing input/output schema, explicitly define risk bands/warnings and score semantics,
add readiness/load-failure tests and integrate with Luca. The current HTTP scaffold correctly
continues to return MODEL_NOT_READY; no full API was added without that integration work.

## Reproduce

See `ml/README.md` for environment/data setup. From the repository root:

```sh
source .venv/bin/activate
python -m ml.src.train
python -m unittest discover -s tests -v
python -m ml.run_eda ml/notebooks/EDA.ipynb ml/notebooks/02_preprocessing.ipynb ml/notebooks/03_model_training.ipynb
python -m ml.src.predict --input docs/contracts/examples/sensor-input.json
```

The last command uses a hand-written illustrative fixture for inference smoke testing;
its output is not evaluation evidence or the final HTTP response contract.

## Changed files

New: `ml/src/__init__.py`, `preprocessing.py`, `feature_engineering.py`, `train.py`, `predict.py`;
`ml/notebooks/02_preprocessing.ipynb`, `03_model_training.ipynb`; `tests/test_ml_pipeline.py`;
`docs/ml-phase2-results.md`, `docs/ml-phase2-metrics.json`.
Updated: `ml/run_eda.py` (accepts multiple notebooks while preserving the original default),
`ml/notebooks/EDA.ipynb` (verified outputs), `ml/README.md`, the three root README status
paragraphs, `docs/project-plan.md` and `docs/requirements.md`.

AI assistance: Codex implemented and executed this experiment, tests and documentation;
all reported numerical results were computed from the recorded source CSV. Course disclosure
requirements should be reflected in the eventual submission.
