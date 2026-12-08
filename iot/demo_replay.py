"""Replay curated AI4I records for the local integration demo."""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import time

from iot.simulator import map_row


DEFAULT_CSV = Path(__file__).resolve().parents[1] / "data/raw/ai4i2020.csv"
TOPIC = "smart-maintenance/machine-001/telemetry"
POSITIONS = {"low": 0, "high": 50, "invalid": 0}


def read_selected_rows(path, positions):
    """Select zero-based CSV data-row positions, excluding the header."""
    remaining = set(positions)
    rows = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        for position, row in enumerate(csv.DictReader(stream)):
            if position in remaining:
                rows[position] = row
                remaining.remove(position)
                if not remaining:
                    break
    if remaining:
        raise ValueError(f"CSV is missing demo row positions: {sorted(remaining)}")
    return rows


def demo_plan(case, include_invalid=False):
    if case == "sequence":
        return ["low", "high", "invalid", "high"] if include_invalid else ["low", "high"]
    if include_invalid:
        raise ValueError("--include-invalid requires --case sequence")
    return [case]


def make_payload(row, case):
    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    payload = map_row(row, timestamp_utc=timestamp)
    if case == "invalid":
        # Deliberate contract violation to exercise the API and IoT error path.
        payload["torque_nm"] = -1.0
    return payload


def nonnegative_seconds(value):
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0:
        raise argparse.ArgumentTypeError("duration must be finite and nonnegative")
    return seconds


def replay(args, steps, rows):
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

        for index, case in enumerate(steps):
            position = POSITIONS[case]
            payload = make_payload(rows[position], case)
            text = json.dumps(payload, allow_nan=False)
            if client is not None:
                result = client.publish(TOPIC, text, qos=1, retain=False)
                result.wait_for_publish(timeout=5)
                if not result.is_published():
                    raise RuntimeError("MQTT message was not acknowledged")
            print(json.dumps({
                "mode": "published" if client is not None else "dry-run",
                "case": case,
                "csv_position": position,
                "payload": payload,
            }, allow_nan=False), flush=True)
            if client is not None and index + 1 < len(steps):
                time.sleep(args.delay)

        if client is not None and args.idle_seconds:
            print(f"No more messages for {args.idle_seconds:g} seconds.", flush=True)
            time.sleep(args.idle_seconds)
    finally:
        if client is not None:
            client.disconnect()
            client.loop_stop()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV,
                        help="original AI4I CSV (default: data/raw/ai4i2020.csv in this repository)")
    parser.add_argument("--case", choices=["low", "high", "invalid", "sequence"], default="sequence",
                        help="select a CSV sample or the low/high replay sequence")
    parser.add_argument("--include-invalid", action="store_true",
                        help="extend sequence with an invalid input and high sample recovery")
    parser.add_argument("--publish", action="store_true",
                        help="publish to the local MQTT broker; otherwise print the payloads")
    parser.add_argument("--broker-host", default=os.environ.get("MQTT_HOST", "127.0.0.1"))
    parser.add_argument("--broker-port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    parser.add_argument("--delay", type=nonnegative_seconds, default=4,
                        help="seconds between published sequence samples (default: 4)")
    parser.add_argument("--idle-seconds", type=nonnegative_seconds, default=0,
                        help="seconds to stay idle after the last MQTT sample")
    args = parser.parse_args(argv)
    if not 1 <= args.broker_port <= 65535:
        parser.error("broker port must be between 1 and 65535")
    try:
        steps = demo_plan(args.case, args.include_invalid)
        rows = read_selected_rows(args.csv, [POSITIONS[case] for case in steps])
        # Check each selected CSV record before connecting or publishing any step.
        for row in rows.values():
            map_row(row)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))

    try:
        replay(args, steps, rows)
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"MQTT replay failed: {exc}\n")


if __name__ == "__main__":
    main()
