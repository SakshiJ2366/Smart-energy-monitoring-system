import json
import re
from datetime import datetime, timezone

import pytest

from src import config
from src import database as db
from src.monitoring import parse_message, process_message

NOW = datetime(2026, 11, 1, 10, 0, 0, 500, tzinfo=timezone.utc)


def message(reading, **changes):
    data = {k: v for k, v in reading.items() if k != "reading_time"} | {"simulated": True} | changes
    return json.dumps(data).encode()


@pytest.mark.parametrize("payload", [b"", b"hello", b"[1, 2]", b"\xff\xfe", b"[" * 1000, b" " * 5000])
def test_unusable_messages_are_refused(payload):
    with pytest.raises(ValueError):
        parse_message(payload, NOW)


def test_only_simulated_readings_are_accepted(reading):
    with pytest.raises(ValueError, match="simulated"):
        parse_message(message(reading, simulated=False), NOW)


def test_sketch_and_settings_use_the_same_topic():
    sketch = (config.PROJECT_ROOT / "esp32/wokwi/sketch.ino").read_text(encoding="utf-8")
    example = (config.PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    assert re.search(r'MQTT_TOPIC = "(.+?)"', sketch)[1] == re.search(r"^MQTT_TOPIC=(.+)$", example, re.M)[1].strip()


@pytest.mark.database
def test_message_is_stored_once_with_its_cost(conn, reading):
    appliances = db.get_appliances(conn)
    assert process_message(conn, message(reading), appliances, NOW)[0] == "stored"
    assert process_message(conn, message(reading), appliances, NOW)[0] == "duplicate"
    cost, source = conn.execute("SELECT estimated_cost, source FROM energy_readings WHERE source = 'wokwi'").fetchone()
    assert float(cost) == pytest.approx(0.0030347 * 8, abs=1e-6)
    assert source == "wokwi"


@pytest.mark.database
def test_invalid_message_is_not_stored(conn, reading):
    result, reason = process_message(conn, message(reading, voltage=-5), db.get_appliances(conn), NOW)
    assert result == "rejected" and "voltage cannot be negative" in reason
    assert conn.execute("SELECT count(*) FROM energy_readings WHERE source = 'wokwi'").fetchone()[0] == 0


@pytest.mark.database
def test_new_and_historical_readings_are_analysed_together(conn, reading):
    process_message(conn, message(reading), db.get_appliances(conn), NOW)
    db.refresh_daily_summary(conn, NOW.date(), NOW.date())
    summary = db.get_daily_summary(conn, "H001")
    assert len(summary) == 241
    assert summary["energy_kwh"].sum() == pytest.approx(315.85024 + 0.003035, abs=1e-5)
