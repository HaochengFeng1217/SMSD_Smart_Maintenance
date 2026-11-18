# Requirements and acceptance checklist

Unchecked items are planned work; repository initialization is not evidence of system performance.

- [ ] Acquire AI4I 2020 locally and record source URL, license, checksum and acquisition date.
- [ ] Document distributions, missingness, imbalance and cleaning decisions in EDA.
- [ ] Predict `Machine failure`; exclude UDI, Product ID and outcome fields TWF, HDF, PWF, OSF, RNF from predictors. Use only the six sensor feature fields, excluding device/time metadata; document any derived features.
- [ ] Compare Logistic Regression and Random Forest using reproducible splits/seed, train-only preprocessing, precision, recall, F1 and confusion matrices. Discuss false negatives and false positives; do not invent target metric values.
- [ ] Choose thresholds using training/validation evidence, keep test data held out, state calibration limitations and preserve the fitted preprocessing with the model.
- [ ] Replace API 503 scaffold only after loading and testing the evaluated artifact; validate units, schema and feature order. Document model version and score semantics.
- [ ] Replay records through MQTT → Node-RED → API → ThingsBoard; label record replay accurately and exclude labels from messages.
- [ ] Dashboard shows temperatures, speed, torque_nm, risk/warning and unavailable/stale state. Do not claim a live industrial deployment.
- [ ] Test malformed payloads, broker disconnects, duplicates, HTTP timeouts, API unavailability, dashboard updates and recovery. Record actual latency/delivery observations separately from ML KPIs.
- [ ] Export sanitized flow/dashboard files; document package/platform versions and local setup. No raw data, access tokens, passwords or runtime credential exports in Git.
- [ ] Reproduce from a clean environment, document limitations and record AI assistance.
- [ ] Rehearse a balanced two-person demo, prepare backup video and check course deliverables.

Evidence template: date; owner; commit; environment; input/fixture; command; expected behavior; observed behavior; artifact reference; unresolved issue. Keep generated logs/models local and commit only reviewed, non-sensitive summaries.
