# Requirements and acceptance checklist

Checked items have implementation or test evidence. The [local integration test](integration-validation.md) records the verified subset of the remaining joint acceptance checks.

- [x] Acquire AI4I 2020 locally and record source URL, license, checksum and acquisition date.
- [x] Document distributions, missingness, imbalance and cleaning decisions in EDA.
- [x] Predict `Machine failure`; exclude UDI, Product ID and outcome fields TWF, HDF, PWF, OSF, RNF from predictors. Use only the six sensor feature fields, excluding device/time metadata; document any derived features.
- [x] Compare Logistic Regression and Random Forest using reproducible splits/seed, train-only preprocessing, precision, recall, F1 and confusion matrices. Discuss false negatives and false positives; do not invent target metric values.
- [x] Choose thresholds using training/validation evidence, keep test data held out, state calibration limitations and preserve the fitted preprocessing with the model.
- [x] Serve the evaluated model through FastAPI with health checks, unit and schema validation, model version and score semantics. Verify local HTTP success and error cases. See [local API verification](phase3-validation.md).
- [x] Replay AI4I sensor records through MQTT → Node-RED → API → ThingsBoard. Label the data as record replay and exclude source labels from messages. See the [local integration test](integration-validation.md).
- [ ] Dashboard shows temperatures, speed, torque_nm, risk/warning and unavailable/stale state. Do not claim a live industrial deployment.
- [ ] Test malformed payloads, broker disconnects, duplicates, HTTP timeouts, API unavailability, dashboard updates and recovery. Record actual latency/delivery observations separately from ML KPIs.
- [ ] Export sanitized flow/dashboard files; document package/platform versions and local setup. No raw data, access tokens, passwords or runtime credential exports in Git.
- [x] Reproduce the ML environment and measured results with the shipped locks. See [reproduction steps](reproducibility.md) and [experiment limitations](ml-phase2-results.md).
- [ ] Reproduce the joint IoT demo from a clean environment and record AI assistance for the course deliverables.
- [ ] Rehearse a balanced two-person demo, prepare backup video and check course deliverables.

Evidence template: date; owner; commit; environment; input/fixture; command; expected behavior; observed behavior; artifact reference; unresolved issue. Keep generated logs/models local and commit only reviewed, non-sensitive summaries.
