# IoT and dashboard — Luca

`simulator.py` provides record mapping, validation, dry-run output and optional local MQTT publishing. Device/time metadata is carried in the payload and excluded from model features. The simulator stamps each emission with UTC replay time. The external IoT flow is not deployed or validated.

1. Run `python -m iot.simulator --example`; inspect the agreed eight-field payload.
2. Replay a locally acquired AI4I CSV using `--csv data/raw/ai4i2020.csv`. Only sensor fields are sent; source labels/IDs are dropped. Default mode prints JSON.
3. Install `iot/requirements.txt`, configure a local MQTT broker and use `--publish`. Environment: MQTT_HOST, MQTT_PORT, MQTT_TOPIC (or --broker-host, --broker-port, --topic, --device-id), optional MQTT_USERNAME/PASSWORD. Use a dedicated local broker; no public broker or credentials are included.
4. Node-RED (`node-red/flow.json`): MQTT input → validate → HTTP POST /predict → handle status/errors → map telemetry → ThingsBoard. Expect 503 `MODEL_NOT_READY` until the model is integrated; the flow then shows `prediction_status: unavailable`. Verified locally for: success (stub API), API unreachable, 503. For independent UI work, use a clearly labelled manual MOCK fixture from `docs/contracts/examples/`.
5. Export a sanitized flow into `node-red/` and a sanitized dashboard into `thingsboard/`. Include exact import/setup instructions, platform versions and required environment variables. Never export credentials, tokens or runtime state.
6. Show temperatures, speed, torque_nm, risk and warning; handle stale inputs and unavailable predictions. Test disconnects, timeouts, duplicates and recovery with recorded observations.

Current simulator defaults: one-second replay interval, QoS 1, non-retained messages; `--limit` controls record count. This is independent record replay, not measured machine dynamics. TLS, robust reconnect/retry, dashboards and end-to-end tests remain work packages. MQTT delivery success does not demonstrate ML accuracy.

## Local stack

Setup (Linux only, Node-RED uses host networking):

```sh
cp iot/.env.example iot/.env   # then paste THINGSBOARD_ACCESS_TOKEN (git-ignored)
docker compose -f iot/docker-compose.yml up -d
```

Compose reads `iot/.env` automatically and fails with a clear message if the token is missing. For the simulator (shell, not Compose), load the same file first: `set -a; . iot/.env; set +a`.

| Service | Address | Notes |
|---|---|---|
| Mosquitto 2 | `127.0.0.1:1883` | Anonymous, loopback only, development use only. Config: [mqtt/mosquitto.conf](./mqtt/mosquitto.conf) |
| Node-RED | `127.0.0.1:1880` | Editor, loopback only. Settings: [node-red/settings.js](./node-red/settings.js) |
| ThingsBoard 4.0.1 | `127.0.0.1:8080` | Container port 9090. First start takes 1–2 minutes. Login `tenant@thingsboard.org`; change the password before any non-local use |

- Device `machine-001` (type `default`) is created in ThingsBoard. Its access token is copied from the UI (*Device → Copy access token*) and put into `iot/.env` as `THINGSBOARD_ACCESS_TOKEN`. Never commit it.
- Import the flow in Node-RED: copy `node-red/flow.json` into the Node-RED data volume as `flows.json`, then restart the container. The broker and URLs use the environment variables from `docker-compose.yml`.
- Test: `python -m iot.simulator --example --publish --limit 1` (use the project venv with `paho-mqtt`). The result appears in ThingsBoard as latest telemetry.
- Prediction API is only reachable on loopback: `python -m ml.predict_api --port 8000`. Node-RED reads it via `PREDICTION_API_URL`.
- Remote use requires TLS and a password file (`mosquitto_passwd`), with credentials from the environment, never committed.
- Runtime data lives in named Docker volumes (`mosquitto-data`, `node-red-data`, `tb-data`, `tb-logs`), not in Git.

## Tests

- Flow logic (success, unavailable, invalid responses, recovery): `node iot/node-red/test/map-prediction.test.js`. The test loads the function from `flow.json`, so it checks the deployed code. No extra dependencies; Node 14+ is enough.
