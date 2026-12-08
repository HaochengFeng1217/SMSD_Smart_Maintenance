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

The ML deliverables on `feature/ml` include the [executed notebooks](../ml/notebooks), a reproducible model export, the [prediction API](api-integration.md) and the [evaluation report](ml-phase2-results.md). The IoT deliverables are the simulator, sanitized Node-RED flow and ThingsBoard dashboard exports, and integration test records.

## Milestones from the discussion

The dates below are the planning targets from the discussion. See the [ML evaluation report](ml-phase2-results.md) and [local API verification](phase3-validation.md) for what was measured.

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

1. Haocheng starts the local API and demonstrates model readiness, one valid
   prediction and one rejected payload. See [API setup](api-integration.md).
2. Luca confirms the reachable API address and connects the MQTT replay,
   Node-RED and ThingsBoard components.
3. Both review the [v1 contract](data-contract.md) and verify success,
   unavailable/stale behavior and recovery on the joint setup.

The [local Phase 3 verification](phase3-validation.md) covers Haocheng's
FastAPI service, trusted model load, API tests and independent HTTP client.
The joint setup has since been exercised on the integration branch; see the [integration test evidence](integration-validation.md) and [presentation runbook](demo-runbook.md). The actual presentation computer and course deliverables still need joint confirmation.
