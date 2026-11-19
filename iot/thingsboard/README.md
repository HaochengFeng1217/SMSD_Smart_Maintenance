# ThingsBoard (local development)

ThingsBoard Community Edition 4.0.1 (`thingsboard/tb-postgres:4.0.1`), started with [../docker-compose.yml](../docker-compose.yml).

- Start: `docker compose -f iot/docker-compose.yml up -d thingsboard`. The first start takes about 1–2 minutes before the web UI responds.
- Web UI and REST API: `http://127.0.0.1:8080` (container port 9090, bound to loopback only).
- Default tenant login for this local instance: `tenant@thingsboard.org`. Change the password in the UI before any non-local use. The password is not stored in this repository.
- Device: `machine-001` (type `default`), created via `POST /api/device`. Its access token is shown in the UI under *Device → Copy access token* and must be supplied to Node-RED through a local environment variable (`THINGSBOARD_ACCESS_TOKEN`), never committed.
- Data: named Docker volumes `tb-data` and `tb-logs`.

Dashboard export (sanitized JSON, no tokens or runtime state) will be added to this folder once the dashboard exists.
