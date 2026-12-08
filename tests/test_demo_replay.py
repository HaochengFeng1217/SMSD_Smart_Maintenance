import csv
import json

import pytest

from iot.demo_replay import main, read_selected_rows
from iot.simulator import COLUMNS
from ml.contract import validate


@pytest.fixture
def fixture_csv(tmp_path):
    # Small test fixture; actual demo positions are tested against AI4I locally.
    path = tmp_path / "fixture.csv"
    columns = ["Type", *COLUMNS.values(), "Machine failure", "UDI"]
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for index in range(51):
            writer.writerow(dict(zip(columns, ["L", 300, 310, 1500, 40, index, 0, index + 1])))
    return path


def test_demo_sequence_uses_requested_rows_and_invalid_case(fixture_csv, capsys):
    main(["--csv", str(fixture_csv), "--include-invalid"])
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [event["csv_position"] for event in events] == [0, 50, 0, 50]
    assert [event["case"] for event in events] == ["low", "high", "invalid", "high"]
    for event in events:
        assert event["mode"] == "dry-run"
        payload = event["payload"]
        assert payload["tool_wear_min"] == event["csv_position"]
        assert "Machine failure" not in payload and "UDI" not in payload
        if event["case"] == "invalid":
            with pytest.raises(ValueError, match="torque_nm"):
                validate(payload)
        else:
            validate(payload)


def test_missing_demo_position_is_rejected(fixture_csv):
    with pytest.raises(ValueError, match="missing demo row positions"):
        read_selected_rows(fixture_csv, [51])
