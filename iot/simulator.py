"""Replay independent records; default is dry-run, never a real sensor stream."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
import time
from pathlib import Path
from ml.contract import validate, CONTRACTS

COLUMNS = {
    "air_temperature_k": "Air temperature [K]",
    "process_temperature_k": "Process temperature [K]",
    "rotational_speed_rpm": "Rotational speed [rpm]",
    "torque_nm": "Torque [Nm]",
    "tool_wear_min": "Tool wear [min]",
}


def map_row(row, device_id="machine-001", timestamp_utc=None):
    timestamp_utc = timestamp_utc or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return validate(dict(device_id=device_id, timestamp_utc=timestamp_utc, type=row["Type"], **{key: float(row[column]) for key, column in COLUMNS.items()}))


def records(path, device_id="machine-001"):
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        for line, row in enumerate(csv.DictReader(stream), start=2):
            try:
                yield map_row(row, device_id)
            except (KeyError, ValueError) as exc:
                raise ValueError("Invalid CSV record at line %s: %s" % (line, exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", action="store_true")
    source.add_argument("--csv", type=Path)
    parser.add_argument("--device-id", default="machine-001")
    parser.add_argument("--topic", default=None)
    parser.add_argument("--broker-host", default=os.environ.get("MQTT_HOST", "localhost"))
    parser.add_argument("--broker-port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    parser.add_argument("--publish", action="store_true", help="Publish to a configured local broker")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    if args.limit < 1 or not 0 <= args.interval < float("inf"):
        parser.error("limit must be positive and interval finite/nonnegative")
    stream = [validate(json.loads((CONTRACTS / "examples/sensor-input.json").read_text()))] if args.example else records(args.csv, args.device_id)
    client = None
    try:
        if args.publish:
            import paho.mqtt.client as mqtt
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            username = os.environ.get("MQTT_USERNAME")
            if username:
                client.username_pw_set(username, os.environ.get("MQTT_PASSWORD"))
            client.connect(args.broker_host, args.broker_port, 60)
            client.loop_start()
        for index, payload in enumerate(stream):
            if index >= args.limit:
                break
            payload["device_id"] = args.device_id
            payload["timestamp_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            validate(payload)
            text = json.dumps(payload, allow_nan=False)
            if client:
                result = client.publish(args.topic or os.environ.get("MQTT_TOPIC") or ("smart-maintenance/%s/telemetry" % args.device_id), text, qos=1, retain=False)
                result.wait_for_publish(timeout=5)
                if not result.is_published():
                    raise RuntimeError("MQTT message was not acknowledged")
            print(text, flush=True)
            if index + 1 < args.limit:
                time.sleep(args.interval)
    finally:
        if client:
            client.disconnect()
            client.loop_stop()


if __name__ == "__main__":
    main()
