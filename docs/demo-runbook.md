# Integrated demo runbook

**Demo date: Monday, 14 December 2026.** Use the demo computer and the
`integration/ml-iot` branch. The flow replays independent AI4I 2020 records
through Mosquitto, Node-RED, FastAPI and ThingsBoard. The HTTP prediction comes
from the trained model. This runbook gives the expected observations and points
to the separately recorded [integration evidence](integration-validation.md).

## 1. Prepare the demo computer

Do the initial setup and run a full rehearsal before the presentation. Run the
shell commands from the repository root. The example assumes one computer,
Python 3.11.11, uv and Docker Desktop with host networking enabled. The same
Compose setup supports Linux host networking. Container versions are pinned
by digest in [docker-compose.yml](../iot/docker-compose.yml). The tested versions
are Node-RED 5.0.10, Mosquitto 2.1.4 and ThingsBoard 4.0.1, with manifests that
include arm64 and amd64. Live verification was performed on the Mac.

```sh
git status --short --branch
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt -r iot/requirements.txt
uv pip check
```

If the environment already exists, activate it and run the dependency commands
without recreating the virtual environment.

For a fresh clone, use `git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git`.
Follow the [ML guide](../ml/README.md#2-get-the-dataset) to obtain AI4I 2020 and
place the original CSV at `data/raw/ai4i2020.csv`. Copy the already verified local
CSV if it is available rather than downloading again. Check the checksum:

```sh
shasum -a 256 data/raw/ai4i2020.csv
```

The recorded CSV SHA-256 is
`dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e`.
The expected scores below refer to that exact CSV and the Phase 2 model artifact.

If the trusted pipeline and matching metadata already exist in `ml/models/`, reuse
them. Otherwise generate both from the verified CSV before the rehearsal.

```sh
python -m ml.src.train --csv data/raw/ai4i2020.csv
```

Verify the code and the replay selection before starting the stack:

```sh
python -m pytest -q
SMSD_TEST_REAL_MODEL=1 python -m pytest -q
node iot/node-red/test/map-prediction.test.js
python -m iot.demo_replay --csv data/raw/ai4i2020.csv --case sequence --include-invalid
```

The last command previews the [replay client](../iot/demo_replay.py) in dry-run
mode and prints the actual request payloads without publishing. The model artifacts, CSV, local credentials and runtime
volumes are intentionally outside Git.

## 2. Start services and bind the dashboard

| Terminal / browser | Command or address |
| --- | --- |
| Terminal A | FastAPI on `127.0.0.1:8000` |
| Terminal B | Compose commands and MQTT replay |
| Node-RED editor | http://127.0.0.1:1880 |
| ThingsBoard | http://127.0.0.1:8080 |
| FastAPI OpenAPI docs | http://127.0.0.1:8000/docs |

In Terminal A, activate the project environment and leave the API running.

```sh
source .venv/bin/activate
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

In Terminal B, at the repository root:

```sh
source .venv/bin/activate
curl -fsS http://127.0.0.1:8000/health
test -e iot/.env || cp iot/.env.example iot/.env
docker compose --env-file iot/.env -f iot/docker-compose.yml up -d thingsboard mosquitto
```

Check that health reports `model_ready: true`, the saved model version and the
decision threshold. Wait until the ThingsBoard login page responds.

For a first installation, create or select **Devices → machine-001** under the
ThingsBoard tenant. Copy that device's access token to
`THINGSBOARD_ACCESS_TOKEN` in `iot/.env`. Keep the actual token local and off the
presentation screen. The demo environment values should point to broker
`127.0.0.1:1883`, API `http://127.0.0.1:8000` and ThingsBoard
`http://127.0.0.1:8080`.

Start Node-RED after saving the device token.

```sh
docker compose --env-file iot/.env -f iot/docker-compose.yml up -d node-red
docker compose --env-file iot/.env -f iot/docker-compose.yml ps
```

In the Node-RED editor, import the current
[`iot/node-red/flow.json`](../iot/node-red/flow.json) and click **Deploy**.
For an existing deployment, check that only one copy of the Smart Maintenance
flow is active. Replace an outdated copy with the current export before the
rehearsal. Check that the MQTT input shows connected.

Open ThingsBoard and import
[`iot/thingsboard/smart_maintenance.json`](../iot/thingsboard/smart_maintenance.json)
under **Dashboards**. If already imported, make sure the current dashboard
export is deployed, including the warning card and five-minute replay charts.
Open it in edit mode, go to
**Entity aliases**, edit `Machine`, and set **Single entity → Device →
machine-001** on this instance. Save the alias and dashboard. Keep the
dashboard and the device's **Latest telemetry** page available in separate
tabs. Existing volumes retain previous imports and device data between starts.
The four replay charts display individual points from the last five minutes.
The `Modellhinweis` card displays the warning telemetry in place of an
unconfigured alarm table.

## 3. Live walkthrough

Use Terminal B to publish each case. Run one command at a time and allow the
dashboard to update before continuing. Each selected CSV record is sent with a
fresh UTC emission timestamp and contains exactly the v1 sensor fields. Source
labels and IDs are excluded; the low/high names identify the demonstration
cases. An MQTT acknowledgment means the broker accepted the message. A change
in the dashboard demonstrates the additional downstream steps.

### A. Observe a normal prediction

```sh
python -m iot.demo_replay --case low --csv data/raw/ai4i2020.csv --publish
```

**Expected** from CSV position 0: `prediction_status: ok`,
`risk_level: low`, score 0, and a fresh update timestamp.

### B. Observe a failure prediction

```sh
python -m iot.demo_replay --case high --csv data/raw/ai4i2020.csv --publish
```

**Expected** from CSV position 50: `prediction_status: ok`,
`risk_level: high`, score approximately 0.95736 and a failure flag. The
warning and sensor values should update for this record. Scores are
uncalibrated classifier outputs for the current synthetic observation.

### C. Verify invalid input and recovery

```sh
python -m iot.demo_replay --case invalid --csv data/raw/ai4i2020.csv --publish
```

**Expected:** the intentional negative torque receives HTTP 422 and is
forwarded with `prediction_status: unavailable` and `risk_level: unavailable`.
Inspect the update timestamp and reason. The invalid sample is not stored as
new sensor telemetry. Any retained earlier numeric score must be treated as
previous history.

```sh
python -m iot.demo_replay --case high --csv data/raw/ai4i2020.csv --publish
```

**Expected:** a new successful high-risk result. The previous record's error
no longer supplies the current prediction status.

### D. Demonstrate freshness and recovery

The watchdog checks freshness once per second and sends a stale status once
when 15 seconds pass without accepted telemetry. Refresh the high case and
pause for 20 seconds to allow the dashboard to catch up.

```sh
python -m iot.demo_replay --case high --csv data/raw/ai4i2020.csv --publish --idle-seconds 20
```

**Expected:** `prediction_status: stale` and `risk_level: stale`, with a warning
that current sensor data is missing. The watchdog does not refresh the
timestamps of earlier sensor values, model scores or prediction checks. Resume
with a low or high replay and confirm a new `ok` result. The stale update requires
Node-RED and ThingsBoard to be running and reachable. An old score remains
historical even when stored as the latest numeric value in ThingsBoard.

The shorter scripted sequence performs A, B, C and recovery before pausing.

```sh
python -m iot.demo_replay --case sequence --include-invalid --delay 4 --idle-seconds 20 --csv data/raw/ai4i2020.csv --publish
```

### E. Optional API outage test during rehearsal

Stop only the API process in Terminal A with Ctrl+C. Replay the high case in
Terminal B. Expected: the latest status is unavailable, with the network
failure reason in telemetry. Restart the API with the same command from step 2,
confirm `model_ready: true`, and replay high again. Expected: another successful
prediction. Repeat this during the presentation only if rehearsed and time permits.

## 4. Recovery and quick checks

| Symptom | Check and recovery |
| --- | --- |
| API health is unavailable | Confirm that the trusted model and matching metadata are both present, verify dependency versions and regenerate if needed. Restart in Terminal A. |
| Node-RED editor unavailable or MQTT disconnected | Ensure Docker Desktop is running, host networking is enabled and Compose reports all three services up. Inspect the Node-RED editor and broker status. |
| API ready but no prediction reaches ThingsBoard | Check the deployed current flow, `PREDICTION_API_URL`, device token and the Node-RED Debug sidebar. A local URL must refer to the demo computer. |
| Latest telemetry updates but dashboard does not | Confirm the dashboard `Machine` alias points to this instance's machine-001, save dashboard editing and refresh the page. Check the display time range. |
| HTTP 422 on a valid case | Confirm the original CSV checksum and unit-labelled v1 input, and verify that the normal case has no negative torque or extra fields. |
| Prediction unavailable or stale | Verify API and broker readiness, then publish one fresh known case and wait for a current result. |

For local diagnostics:

```sh
docker compose --env-file iot/.env -f iot/docker-compose.yml ps
docker compose --env-file iot/.env -f iot/docker-compose.yml logs --tail=30 mosquitto node-red thingsboard
curl -fsS http://127.0.0.1:8000/health
```

Keep runtime logs containing local credentials private. If service URLs or the
ThingsBoard token changed, recreate Node-RED so the container gets the new
environment.

```sh
docker compose --env-file iot/.env -f iot/docker-compose.yml up -d --force-recreate node-red
```

If the IoT stack cannot recover within the demo slot but FastAPI is ready, show
the independent live ML demonstration. This bypasses the integrated path, so
explain which part could not be shown.

```sh
python -m ml.demo_client --limit 4 --delay 0.2
```

## 5. Observed evidence and shutdown

The [integration evidence](integration-validation.md) documents low/high
predictions, invalid input, malformed messages, request timeout, API stop and
recovery, and the watchdog transition after inactivity. The older 2 December
test used the previous flow and retained the last risk and timestamp during a
pause. The updated flow was verified to send a stale status once without
refreshing sensor or model timestamps. The expectations in this runbook guide
the live demonstration and do not count as additional test results.

A clean-volume rehearsal on the same Mac also passed with a freshly created
Python environment, device, flow and alias binding. See the final acceptance
record for the measured outcomes. Record any changes or mismatches during the
rehearsal on the actual presentation computer. Distinguish current-record
model predictions from the [held-out ML metrics](ml-phase2-results.md). Stop
publishing after the demo, stop FastAPI with Ctrl+C, and stop the Compose
services when no longer needed.

```sh
docker compose --env-file iot/.env -f iot/docker-compose.yml stop
```

Keep the named volumes for the next startup so the Node-RED flow and ThingsBoard
data survive.
