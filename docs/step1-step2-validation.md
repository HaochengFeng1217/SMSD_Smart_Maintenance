# Step 1 + Step 2 validation — 19 November 2026

## Repository inspection

- Cloned the actual remote `https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git`.
- Base/default branch: `main`, HEAD `d172bf51b9f47fc5934a2484920ca616fee7be57`.
- Latest base commit: “Add German and Chinese README language buttons”,
  18 November 2026, 17:14:45 +0100. Earlier commits added dashboard, Node-RED,
  reports and notebook placeholders.
- Only `main` existed on the remote before this work; created `feature/ml` from
  that exact commit. Rechecked remote before committing: same HEAD, no other branches.
- Existing structure: `ml/`, `iot/`, `data/`, `docs/`, `tests/`; no AGENTS.md in this repository.
- Existing code: `ml/contract.py`, `ml/predict_api.py`, `iot/simulator.py` and starter tests.
  Existing v1 input/output schemas and examples were preserved. `ml/notebooks/`
  contained only `.gitkeep`; no raw CSV, EDA or model existed.
- The GitHub connector returned 404; authenticated local Git access succeeded.
  No repository authorization change was needed.
- Accessible local Codex project files were searched for AI4I CSVs; none were found.
  Prior SMSD starter files were found but not used as the repository source.

## Environment and verification

Validated on macOS ARM64, CPython 3.11.11, isolated `.venv`.
Full transitive versions are in `ml/requirements.lock.txt`.

Commands actually run from repository root:

```sh
uv pip check --python .venv/bin/python
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m ml.run_eda
```

- Dependency check: all 106 installed packages compatible.
- Unit tests: 8 passed, including existing API/contract tests and new allowlist,
  missing-file and invalid-target checks. Localhost ports were enabled for tests
  and the notebook kernel after the restricted first run could not bind ports.
- Notebook: all 9 code cells executed; 5 embedded figures; notebook format validated.
  Histogram and correlation layouts were visually inspected.
- All 10,000 records passed the existing simulator mapping and v1 input validation.
- No `iot/` code or models were changed. Shared README status paragraphs and the planning checklist were updated narrowly to reflect completed EDA; other members' implementation files were preserved.
- Raw CSV and `.venv` remain ignored; no credentials, raw CSV or model artifacts staged.
- Notebook execution records its base Git SHA plus working changes because its
  generated outputs are committed together with the implementation.

## Actual CSV observations

Source and exact checksum: `docs/data-provenance.md`.

| Check | Observed result |
| --- | ---: |
| Rows × columns | 10,000 × 14 |
| Missing cells | 0 |
| Full-row duplicates | 0 |
| Six-input duplicates | 0 |
| No failure (target 0) | 9,661 (96.61%) |
| Failure (target 1, minority) | 339 (3.39%) |
| Majority/minority ratio | 28.50 : 1 |

Target is `Machine failure`. Only `Type` and five sensors are eligible inputs.
`UDI`, `Product ID`, `TWF`, `HDF`, `PWF`, `OSF`, `RNF`, target and transport
metadata are excluded. Notebook outputs contain full dtypes and descriptive
statistics. No rows were removed or resampled and no preprocessing was fitted.

## Remaining coordination and scope

Sensor-input v1 is the fixed implementation baseline (Kelvin, rpm, Nm, min).
Luca's acceptance is not recorded and must not be implied. No message was sent.
The notebook discusses dependence-aware splitting and training-fold-only balancing
for later work. No model training, forecasting claim, performance metrics or API
model integration is included in Step 1/2.
