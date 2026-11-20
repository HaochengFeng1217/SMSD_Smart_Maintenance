# Phase 3 verification — 20 November 2026

## Inspection before changes

Fetched the actual GitHub remote. Its only branches were main and feature/ml.
feature/ml was `ba179bbe6fd71279575ea007c72b67cdd03a026e`; main was
`d172bf51b9f47fc5934a2484920ca616fee7be57`. The working tree was clean.
Reviewed existing ML code, pipeline export, notebooks, environment, schemas and
documentation. The Phase 2 source hashes, data provenance, stratified split records,
train-only preprocessing and validation-only selection were preserved. The trusted
local model and metadata already existed; a real API and client did not.

Before implementation, reran all 15 existing unit tests and all three notebooks.
All passed. The training notebook revalidated source/data hashes and equality of
reloaded scores/predictions for all 2,000 test rows. No retraining, model selection,
threshold optimization or additional scientific performance experiment was performed.
The real CSV remains 10,000 x 14 with 339 failures (3.39%). The Phase 2 metrics and
scientific limitations remain the measured baseline, not improved API metrics.

## Implementation

Added `ml/api.py`: strict Pydantic input validation, checked-in v1 contract validation,
trusted model loading at lifespan startup, checksum/dependency/version/threshold checks,
actual exported-pipeline inference, schema-valid responses, explicit presentation bands,
health/readiness and graceful unavailable/error handling. Loads an existing artifact
without executing training notebooks. The application never trains on requests.

Added `ml/demo_client.py` for external HTTP requests from real CSV samples, plus
an invalid negative-torque request. It reuses the existing row mapping without changing
any IoT code. Metadata is not passed to the classifier. Labels are used only to include
an illustrative failure example among sampled requests, never as model inputs.

The existing eight input and five output JSON fields/units and schemas are unchanged.
The legacy `ml.predict_api` entry point remains a historical scaffold and still returns
503. FastAPI is a separate entry point: `ml.api:app`.

Dependencies are isolated in `ml/requirements-api.txt` and its resolved API lock,
constrained by the unchanged ML lock. Python 3.11.11, macOS ARM64; 116 installed
packages passed `uv pip check`. New API tools use FastAPI 0.115.6, Pydantic 2.10.4,
Uvicorn 0.34.0, pytest 8.3.4 and HTTPX 0.28.1.

## Executed evidence

- `python -m pytest -q`: **47 passed**, 3 dependency deprecation warnings, no failures
  (final run: 2.02 seconds). Includes all 15 existing tests plus 32 API cases.
- API tests load the real exported model, compare actual API/direct predictions on
  six real records (both label classes), and validate all response fields against v1.
- Tests cover required fields, strict types, invalid domains, non-finite numbers,
  forbidden leakage fields, calendar timestamps, media type, JSON syntax, body limit,
  health, missing/corrupt artifacts, inference failure and illustrative band boundaries.
- All three existing notebooks executed and format-validated: EDA (9 code cells),
  preprocessing (3) and model results (6), including exact saved-model reload checks.
- Actual Uvicorn process bound to 127.0.0.1:8000. A separate Python client sent four
  dataset requests over HTTP, received four 200 predictions, then received the expected
  422 INVALID_INPUT for negative torque. `/health` reported model_ready=true.
- Both server and client were stopped after the smoke demonstration; no background
  server was left running. Local execution logs are ignored under ml/reports/.

Observed demonstration responses (zero-based CSV positions):

| Position | model_score | predicted_failure | risk_level |
| --- | ---: | --- | --- |
| 0 | 0.0 | false | low |
| 50 | 0.957361111111111 | true | high |
| 2500 | 0.016333333333333335 | false | low |
| 5000 | 0.0 | false | low |

These are actual smoke-test outputs, not held-out evaluation or chronology evidence.
The client does not implement MQTT, Node-RED or ThingsBoard and does not replace Luca's work.

Model SHA-256: `dadf1fb435e2b854b87c6ddf232e5630b14918523e56b48adfc8549ec5010ccb`.
The Phase 2 training source, ML lock and model checksums are unchanged. Raw CSV and
all joblib/metadata/experiment files remain ignored; no dataset, model, credential
or local execution log is committed. IoT files and JSON schemas are untouched.

## Score policy and outstanding work

Saved decision threshold: 0.23905555555555555 (selected in Phase 2 validation only).
High means score >= threshold; medium starts at half that threshold; low is below
half. The medium boundary is a UI convention and has not been optimized or calibrated.
Scores, bands and warning text are not industrial safety guarantees or real-world
failure probabilities. AI4I labels current-record synthetic failure, not time-to-failure.
Previous full-file EDA and generated dependencies limit independent-generalization claims.

Luca's contract acceptance, host networking and actual MQTT/Node-RED/ThingsBoard
integration remain pending. No IoT deployment or future failure forecasting was tested.
The local API has no authentication/TLS; it is not a production internet service.
Next joint step: follow `api-integration.md`, confirm reachable API host, verify health,
send the unchanged payload through Node-RED and exercise unavailable/stale behavior.

## Files

New: `ml/api.py`, `ml/demo_client.py`, `ml/requirements-api.txt`,
`ml/requirements-api.lock.txt`, `tests/test_api.py`, `docs/api-integration.md`,
`docs/phase3-validation.md`.
Updated: ML README, three root README status paragraphs, data contract runtime notes,
Luca handoff, project plan, requirements checklist and three executed notebook outputs.
No existing implementation was replaced. All work stays on feature/ml, with no merge to main.
