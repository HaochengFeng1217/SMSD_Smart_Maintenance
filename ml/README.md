# ML and API — Haocheng

Current implementation: a standard-library HTTP contract scaffold. `python -m ml.predict_api` binds to localhost:8000. It validates requests and returns 503 for valid predictions because no model is integrated. No notebooks or model results have been generated.

1. Acquire data locally; record provenance and checksum.
2. Create `notebooks/EDA.ipynb`: shape, types, class balance, missingness, distributions and correlations.
3. Create `notebooks/model_training.ipynb`: reproducible split, preprocessing pipeline, Logistic Regression and Random Forest comparison. Exclude identifier and failure outcome columns from predictors.
4. Record precision, recall, F1, confusion matrices and false alarm/missed failure tradeoffs. Define thresholds and score semantics from validation evidence.
5. Save the full pipeline under ignored `models/`; integrate prediction in `predict_api.py` only after tests. Replace the development server with an appropriate API deployment before remote use.
6. Document actual results and limitations; coordinate contract changes with Luca.

The shared `contract.py` validator reads the checked-in schemas and handles the current v1 required/object/enum/number/string/boolean/timestamp rules. It is deliberately limited to this contract, not a general JSON Schema engine. Use a full schema library if the contract becomes more complex.
