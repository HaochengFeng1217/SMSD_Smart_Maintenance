# Two-person project plan

## Source and scope

Based on the recovered SMSD discussion and the original 15-page **Smart Maintenance — Trilingual Project Plan**, dated 17 November 2026, located in Downloads and read during initialization. The PDF supplies the later, unit-labelled JSON contract and Luca handoff prompts. It is a proposed team plan, not an approved grading rubric. The course brief itself was not inspected. The repository groups the PDF's illustrative `api/`, `notebooks/`, `simulator/`, `mqtt/` and `node-red/` paths under the requested `ml/` and `iot/` ownership directories. No original PDF is copied into Git.

Goal: an AI4I 2020 record-replay prototype joining ML risk recognition to an IoT dashboard. Target approximately equal effort, not equal task counts. Estimates in the discussion were 32–43 hours per person: 20–25 technical, 5–8 integration, 7–10 documentation/demo. These are planning estimates, not logged work.

## Owners and deliverables

| Work package | Haocheng | Luca |
| --- | --- | --- |
| Data exploration and cleaning | Lead; EDA notebook, distributions, missingness, imbalance checks | Review dataset understanding |
| Feature engineering | Lead; preprocessing pipeline, optional temperature difference; prevent leakage | Confirm input units/mapping |
| Modeling | Logistic Regression baseline and Random Forest comparison; evaluate precision, recall, F1 and confusion matrix | Review service behavior |
| API | Model persistence/inference and score/threshold documentation | Connect and test HTTP requests |
| IoT | Supply schema and assist integration | Python replay simulator, Mosquitto MQTT broker, Node-RED flow, ThingsBoard device/dashboard |
| Warnings and tests | Define evidence-based risk policy | Render warnings, unavailable/stale status, transport/reconnect tests |
| Integration and final outputs | Shared tests, report, slides, rehearsal and peer review | Shared tests, report, slides, rehearsal and peer review |

Planned ML deliverables include `EDA.ipynb`, `model_training.ipynb`, trained artifact, prediction API and evaluation report. IoT deliverables include simulator, sanitized Node-RED flow JSON, sanitized ThingsBoard dashboard JSON and test records. Only starters/placeholders exist now.

## Milestones from the discussion

Step 1–5 update (20 November 2026): environment, EDA, preprocessing, feature comparisons, training/selection and local export are complete on `feature/ml`; see `ml-phase2-results.md` and the historical `step1-step2-validation.md`. API and IoT integration remain pending. Dates below are planning targets, not evidence of completion.

| Dates | Haocheng | Luca | Joint acceptance |
| --- | --- | --- | --- |
| 17–23 Nov 2026 | EDA, cleaning and feature definition | Broker environment, simulator, ThingsBoard setup | Independently runnable initial modules; review contract |
| 24–30 Nov 2026 | Train/evaluate models and API | MQTT → Node-RED → dashboard | Both independent flows demonstrated |
| 1–6 Dec 2026 | API integration/model refinement | Call API and display risk | End-to-end prototype with error handling |
| 7–9 Dec 2026 | Test/fix and prepare explanation | Test/fix and prepare demo | Internal completion and rehearsal by 9 Dec |
| 14 Dec 2026 | Explain data, ML and KPIs | Explain IoT and run live demo | Running prototype and backup recording |
| 15 Dec 2026–13 Jan 2027 | ML/report contribution | IoT/report contribution | Consolidate PDF, slides and code |

The earlier discussion states a 14 December demonstration, expected 13 January submission, <=15-page report and AI-assistance disclosure. Verify these against the course brief; the original brief was not accessible here. Topic approval status also needs confirmation. Avoid unnecessary scope expansion: no second independent dashboard, email alert system, complex database or automatic retraining in the first prototype.

## Immediate handoff

Haocheng: acquire dataset locally with provenance, write EDA, freeze feature/label mapping and reproducible split. Luca: run dry-run simulator, configure a local broker, then create/export Node-RED and ThingsBoard assets. Both: review v1 contract and demonstrate unavailable behavior before real predictions. Rebalance tasks if platform setup or modeling takes longer than estimated.

## Phase 3 update (20 November 2026)

Haocheng's local FastAPI prediction service, trusted-artifact loading, pytest API
checks and independent HTTP client are implemented and verified; see
`api-integration.md` and `phase3-validation.md`. Luca has not started implementation
as reported by Haocheng; no IoT files were modified. Joint networking, transport,
Node-RED/ThingsBoard integration and contract acceptance remain pending.
