# Luca's implementation handoff

You own the IoT side of this two-person Smart Maintenance project. Read `iot/README.md`, `docs/data-contract.md` and `docs/project-plan.md` first. Haocheng owns EDA, preprocessing, ML and the prediction API; do not duplicate that work.

Extend the existing replay simulator, set up a local MQTT broker, implement the Node-RED flow and configure one ThingsBoard dashboard. Preserve the eight JSON input fields and units. Use a visibly labelled manual mock only for independent dashboard development; the real FastAPI service is now available via `ml.api:app` after generating/loading its model. Read `docs/api-integration.md` for setup, health/readiness, payloads, score bands and host/Docker addressing. The legacy `ml.predict_api` scaffold still returns 503. Treat failures as unavailable, never as low risk.

Work on a Luca branch. Export sanitized Node-RED/ThingsBoard JSON and document versioned installation/import steps. Add transport/recovery tests and record actual observations. Never commit raw data, tokens, credentials or fabricated results. Coordinate contract changes and integration tests with Haocheng, then share report and demo work evenly. Refer to the project plan for dates and acceptance criteria.
