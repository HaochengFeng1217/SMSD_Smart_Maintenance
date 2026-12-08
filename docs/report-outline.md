# Report and presentation outline

| Section | Lead |
| --- | --- |
| Industry 4.0 and problem statement | Luca |
| Smart Service Design / FIR cycle | Haocheng |
| Service value and KPIs | Haocheng |
| Data and feature engineering | Haocheng |
| IoT platform, MQTT and OPC UA context | Luca |
| Architecture and system integration | Both |
| Edge AI / service triggers, as actually implemented | Both |
| Evaluation, lessons learned, conclusion | Both |

Aim for equal speaking time: Haocheng explains data, ML and evaluation; Luca explains IoT, dashboard and live demo. Include limitations, dataset replay semantics and AI assistance. Validate report length/deadlines against the course brief. These are outlines, not completed findings.

## Suggested presentation sequence (adapt to the assigned slot)

1. **Both — Problem and service value:** Explain why missed failures and false
   alarms matter; show the architecture and ownership boundary.
2. **Haocheng — ML evidence:** Show `Machine failure` (339/10,000 failures,
   3.39%); remove identifiers/outcome-derived features; explain the stratified
   train/validation/test split, RF comparison and threshold selection. Present
   the untouched test confusion matrix (56 TP, 12 FN, 11 FP, 1,921 TN) and
   Precision 83.58%, Recall 82.35%, F1 82.96%; AP 0.8821. Explain why accuracy
   alone would be misleading and why scores are uncalibrated.
3. **Luca — IoT and integration:** Explain MQTT topic/QoS, replay semantics,
   Node-RED's API request and ThingsBoard's status/measurement widgets.
4. **Both — Demonstration:** Use the [runbook](demo-runbook.md) for low/high,
   invalid input, stale and recovery. Keep the [ML-only fallback](../ml/README.md)
   ready; distinguish demonstration scores from held-out evaluation metrics.
5. **Both — Limits and next steps:** Synthetic independent records (not a real
   chronological machine history); current-record classification (not RUL or
   calibrated probability); local single-device deployment; no production
   alarm lifecycle. Confirm report length, required disclosure and submission
   date with the official course brief. See [AI assistance](ai-assistance.md).
