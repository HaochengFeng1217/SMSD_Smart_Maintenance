"""Validation for the small, checked-in v1 contract (not a general schema engine)."""
import json
import math
import re
from datetime import datetime
from pathlib import Path

CONTRACTS = Path(__file__).resolve().parents[1] / "docs" / "contracts"


def validate(payload, name="sensor-input"):
    schema = json.loads((CONTRACTS / (name + ".schema.json")).read_text())
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    if set(payload) != set(schema["required"]):
        raise ValueError("Fields must be exactly: " + ", ".join(schema["required"]))
    for field, rules in schema["properties"].items():
        value = payload[field]
        if rules["type"] == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(field + " must be a finite number")
            try:
                finite = math.isfinite(value)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError(field + " must be a finite number")
            if "minimum" in rules and value < rules["minimum"]:
                raise ValueError(field + " is below its minimum")
            if "maximum" in rules and value > rules["maximum"]:
                raise ValueError(field + " exceeds its maximum")
            if "exclusiveMinimum" in rules and value <= rules["exclusiveMinimum"]:
                raise ValueError(field + " must be positive")
        elif rules["type"] == "string":
            if not isinstance(value, str) or len(value) < rules.get("minLength", 0):
                raise ValueError(field + " must be a valid string")
        elif rules["type"] == "boolean":
            if not isinstance(value, bool):
                raise ValueError(field + " must be boolean")
        if "pattern" in rules and not re.fullmatch(rules["pattern"], value):
            raise ValueError(field + " has invalid format")
        if rules.get("format") == "date-time":
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(field + " must be a valid UTC replay timestamp") from exc
        if "enum" in rules and value not in rules["enum"]:
            raise ValueError(field + " is not an allowed value")
    return payload
