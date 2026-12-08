# IoT and dashboard — Luca

The simulator replays independent AI4I records over MQTT. Node-RED forwards the
eight-field payload to FastAPI and publishes sensor readings and prediction state
to ThingsBoard. See the [sensor contract](../docs/data-contract.md) and
[API integration guide](../docs/api-integration.md).

## Start the local stack

Run the commands below from the repository root. This configuration uses host
networking for Node-RED. Docker Engine on Linux supports it by default. Docker
Desktop 4.34 and later requires enabling it in Settings. See
[Docker host networking](https://docs.docker.com/engine/network/drivers/host/).
The [Compose file](docker-compose.yml) pins container images by digest. The pinned
manifests support arm64 and amd64. Integration testing was performed on a Mac with
Docker Desktop. The service addresses below assume all components run on the
same host. If the API runs elsewhere, set `PREDICTION_API_URL` in `iot/.env` to an address that
Node-RED can reach, using the guidance in the API integration guide.

| Service | Local address |
| --- | --- |
| Mosquitto 2.1.4 | `127.0.0.1:1883` |
| Node-RED 5.0.10 | `http://127.0.0.1:1880` |
| ThingsBoard 4.0.1 | `http://127.0.0.1:8080` |
| Prediction API | `http://127.0.0.1:8000` |

1. If `iot/.env` does not exist, copy the example. Start ThingsBoard and the
   broker first, with the device token empty.

   ```sh
   test -e iot/.env || cp iot/.env.example iot/.env
   docker compose --env-file iot/.env -f iot/docker-compose.yml up -d thingsboard mosquitto
   ```

2. Wait for ThingsBoard to finish initializing. In ThingsBoard, create or select
   the device `machine-001`, then copy its device access token to
   `THINGSBOARD_ACCESS_TOKEN` in the local `iot/.env`. Git ignores this file.

3. Follow the [ML setup](../ml/README.md) to install the API dependencies and
   generate or locate the model. Start the trained API in a separate terminal.

   ```sh
   python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
   ```

   Fetch `http://127.0.0.1:8000/health` and confirm `model_ready: true`.
   Node-RED reads `PREDICTION_API_URL` as a base URL and appends `/predict`.

4. Start Node-RED after saving the token. Import [flow.json](node-red/flow.json)
   through the Node-RED editor and deploy it. If the flow is already present,
   check that it matches the current export, including the freshness watchdog.
   Replace outdated copies and deploy only one active Smart Maintenance flow.
   Run the same Compose command after changing the token or service URLs so
   Compose recreates Node-RED with the new environment.

   ```sh
   docker compose --env-file iot/.env -f iot/docker-compose.yml up -d node-red
   ```

5. Import the current [smart_maintenance.json](thingsboard/smart_maintenance.json) in
   **Dashboards**. For an existing dashboard, check that it uses the current
   export with the model warning card and five-minute replay charts. Open the
   imported dashboard in edit mode, choose
   **Entity aliases**, and edit the `Machine` alias. Select **Single entity**,
   then **Device → machine-001** on this ThingsBoard instance. Save the alias and
   dashboard. The exported alias references the original device ID, so repeat
   this binding on each fresh instance. See
   [ThingsBoard entity aliases](https://thingsboard.io/docs/user-guide/aliases/).

## Run the demo

Use the [demo runbook](../docs/demo-runbook.md) for the presentation sequence.
With the API and Docker services running, install the MQTT client dependency and
replay the selected AI4I samples from the verified CSV.

```sh
uv pip install -r iot/requirements.txt
python -m iot.demo_replay --csv data/raw/ai4i2020.csv --case low --publish
python -m iot.demo_replay --csv data/raw/ai4i2020.csv --case high --publish
python -m iot.demo_replay --csv data/raw/ai4i2020.csv --case invalid --publish
python -m iot.demo_replay --csv data/raw/ai4i2020.csv --case high --publish --idle-seconds 20
```

The [replay client](demo_replay.py) selects CSV row positions 0 (low) and 50 (high), using the
existing simulator mapping and fresh UTC emission timestamps. The invalid case
deliberately changes torque to -1 Nm. Omit `--publish` to inspect the data without
sending anything. Verify the resulting status in ThingsBoard **Latest telemetry**
and the dashboard after each command. The original `iot.simulator` also accepts
`--example` for a hand-written contract fixture or `--csv` for general replay.

## Availability, freshness and dashboard

- Successful predictions set `prediction_status: ok` and a corresponding
  `risk_level`. Invalid API input and API connection or request errors set
  `prediction_status: unavailable` and a reason. Malformed messages are dropped.
- The watchdog checks once per second. After 15 seconds without new accepted
  telemetry it publishes one `stale` status per idle interval. It updates the
  status, risk display, reason and warning only. The timestamps of earlier
  sensor measurements, model scores and prediction checks stay unchanged.
- A new valid sample restores the current result when the API is ready. Earlier
  values stored in ThingsBoard remain historical. Read the latest prediction
  status before interpreting a result. The watchdog requires reachable
  Node-RED and ThingsBoard services to update the dashboard. A failed stale
  POST is not durably queued or retried; restore services and publish a fresh sample.
- The four sensor charts display individual replay points from the last five
  minutes. They do not describe a real machine's continuous operating history.
  The `Modellhinweis` warning card replaces the unconfigured alarm table and
  shows the actual warning field, without implying a ThingsBoard alarm lifecycle.

The stack binds to loopback for the local demo. Local service data stays in
named Docker volumes. Keep private device tokens and runtime exports out of Git.

## Test the flow mapping

```sh
node iot/node-red/test/map-prediction.test.js
```

The test runs the mapping function directly from the exported flow JSON. It
covers normal predictions, invalid responses, API errors, freshness transitions
and recovery. See the [integration evidence](../docs/integration-validation.md)
for the behavior observed through the running stack.
