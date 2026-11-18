# IoT and dashboard — Luca

`simulator.py` provides record mapping, validation, dry-run output and optional local MQTT publishing. Device/time metadata is carried in the payload and excluded from model features. The simulator stamps each emission with UTC replay time. The external IoT flow is not deployed or validated.

1. Run `python -m iot.simulator --example`; inspect the agreed eight-field payload.
2. Replay a locally acquired AI4I CSV using `--csv data/raw/ai4i2020.csv`. Only sensor fields are sent; source labels/IDs are dropped. Default mode prints JSON.
3. Install `iot/requirements.txt`, configure a local MQTT broker and use `--publish`. Environment: MQTT_HOST, MQTT_PORT, MQTT_TOPIC (or --broker-host, --broker-port, --topic, --device-id), optional MQTT_USERNAME/PASSWORD. Use a dedicated local broker; no public broker or credentials are included.
4. Implement Node-RED: MQTT input → validate → HTTP POST /predict → handle status/errors → map telemetry → ThingsBoard. Preserve device/request correlation. Initially expect 503; display unavailable. For independent UI work, use a clearly labelled manual MOCK fixture from `docs/contracts/examples/`.
5. Export a sanitized flow into `node-red/` and a sanitized dashboard into `thingsboard/`. Include exact import/setup instructions, platform versions and required environment variables. Never export credentials, tokens or runtime state.
6. Show temperatures, speed, torque_nm, risk and warning; handle stale inputs and unavailable predictions. Test disconnects, timeouts, duplicates and recovery with recorded observations.

Current simulator defaults: one-second replay interval, QoS 1, non-retained messages; `--limit` controls record count. This is independent record replay, not measured machine dynamics. TLS, robust reconnect/retry, dashboards and end-to-end tests remain work packages. MQTT delivery success does not demonstrate ML accuracy.
