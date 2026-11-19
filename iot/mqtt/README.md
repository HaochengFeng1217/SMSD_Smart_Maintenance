# MQTT broker (local development)

Broker: Eclipse Mosquitto 2 (`eclipse-mosquitto:2`), started through [../docker-compose.yml](../docker-compose.yml).

- Start only the broker: `docker compose -f iot/docker-compose.yml up -d mosquitto`
- Host/port: `127.0.0.1:1883`, bound to loopback only.
- Configuration: [mosquitto.conf](./mosquitto.conf). Anonymous access is enabled for this loopback-only development setup; this is not acceptable for remote use.
- Topic: `smart-maintenance/machine-001/telemetry`, QoS 1, non-retained.
- Persistence: named Docker volume `mosquitto-data`. No runtime data is stored in Git.

Check the broker and publish a test message:

```sh
docker logs smd-mosquitto
python -m iot.simulator --example --publish --limit 1
```

Remote use requires TLS and a password file (`mosquitto_passwd`) with credentials supplied through the environment, never committed.
