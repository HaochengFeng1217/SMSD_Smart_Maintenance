# Requirements and acceptance checklist

Checked items have implementation or test evidence. The [final presentation acceptance record](integration-validation.md#final-presentation-acceptance--9-december-2026) and the [demo runbook](demo-runbook.md) describe the verified behavior and remaining limitations.

- [x] Acquire AI4I 2020 locally and record source URL, license, checksum and acquisition date.
- [x] Document distributions, missingness, imbalance and cleaning decisions in EDA.
- [x] Predict `Machine failure`; exclude UDI, Product ID and outcome fields TWF, HDF, PWF, OSF, RNF from predictors. Use only the six sensor feature fields, excluding device/time metadata; document any derived features.
- [x] Compare Logistic Regression and Random Forest using reproducible splits/seed, train-only preprocessing, precision, recall, F1 and confusion matrices. Discuss false negatives and false positives; do not invent target metric values.
- [x] Choose thresholds using training/validation evidence, keep test data held out, state calibration limitations and preserve the fitted preprocessing with the model.
- [x] Serve the evaluated model through FastAPI with health checks, unit and schema validation, model version and score semantics. Verify local HTTP success and error cases. See [local API verification](phase3-validation.md).
- [x] Replay AI4I sensor records through MQTT → Node-RED → API → ThingsBoard. Label the data as record replay and exclude source labels from messages. See the [local integration test](integration-validation.md).
- [x] Dashboard shows temperatures, speed, torque_nm, risk/warning and unavailable/stale state. Do not claim a live industrial deployment.
- [x] Verify that the API stopping produces an unavailable prediction for new input and that restarting it restores predictions. See the [restart and recovery test](integration-validation.md#restart-and-recovery-test-on-2-december-2026).
- [x] Verify malformed payloads, broker disconnect and recovery, duplicates, HTTP timeouts and an explicit dashboard stale indication. Keep any latency or delivery measurements separate from ML KPIs.
- [x] Export sanitized flow/dashboard files; document package/platform versions and local setup. No raw data, access tokens, passwords or runtime credential exports in Git.
- [x] Reproduce the ML environment and measured results with the shipped locks. See [reproduction steps](reproducibility.md) and [experiment limitations](ml-phase2-results.md).
- [x] Record known [AI assistance](ai-assistance.md); confirm required disclosure format and Luca’s own disclosure before submission.
- [x] Reproduce the joint IoT demo using fresh isolated Docker volumes and a new locked Python environment on the local Mac.
- [ ] Confirm the actual presentation computer and official course requirements.
- [ ] Rehearse a balanced two-person demo, prepare backup video and check course deliverables.

Evidence template: date; owner; commit; environment; input/fixture; command; expected behavior; observed behavior; artifact reference; unresolved issue. Keep generated logs/models local and commit only reviewed, non-sensitive summaries.
