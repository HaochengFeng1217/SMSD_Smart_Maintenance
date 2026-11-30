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
The service addresses below assume all components run on the same host. If the
API runs elsewhere, set `PREDICTION_API_URL` in `iot/.env` to an address that
Node-RED can reach, using the guidance in the API integration guide.

| Service | Local address |
| --- | --- |
| Mosquitto 2 | `127.0.0.1:1883` |
| Node-RED | `http://127.0.0.1:1880` |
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
   use the existing flow. Run the same Compose command after changing the token
   or service URLs so Compose recreates Node-RED with the new environment.

   ```sh
   docker compose --env-file iot/.env -f iot/docker-compose.yml up -d node-red
   ```

5. Import [smart_maintenance.json](thingsboard/smart_maintenance.json) in
   **Dashboards**. Open the imported dashboard in edit mode, choose
   **Entity aliases**, and edit the `Machine` alias. Select **Single entity**,
   then **Device → machine-001** on this ThingsBoard instance. Save the alias and
   dashboard. The exported alias references the original device ID, so repeat
   this binding on each fresh instance. See
   [ThingsBoard entity aliases](https://thingsboard.io/docs/user-guide/aliases/).

## Run the demo

From the same host, install `iot/requirements.txt` in the project environment and
publish one contract fixture. Check **Latest telemetry** for `machine-001`, then
check the dashboard. The fixture is a hand-written input that receives a real
model prediction.

```sh
uv pip install -r iot/requirements.txt
python -m iot.simulator --example --broker-host 127.0.0.1 --publish --limit 1
```

For real AI4I records, replace `--example` with
`--csv data/raw/ai4i2020.csv` and adjust `--limit`. The simulator sends UTC
emission timestamps and omits source labels and identifiers. If the API request
fails, the flow sends `prediction_status: unavailable` and a reason. Verify that
the next valid record updates the dashboard after the API recovers.

The stack binds to loopback for the local demo. Local service data stays in
named Docker volumes. Keep private device tokens and runtime exports out of Git.

## Test the flow mapping

```sh
node iot/node-red/test/map-prediction.test.js
```

The test runs the mapping function directly from the exported flow JSON. It
covers normal predictions, invalid responses, API errors and recovery. The
integration rehearsal should confirm the same behavior through the running
broker, Node-RED and dashboard.
