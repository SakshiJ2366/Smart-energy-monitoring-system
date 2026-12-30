from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from src import config
from src.data_validation import REQUIRED_FIELDS, validate_csv, validate_reading


def test_correct_reading_is_accepted(reading, appliances):
    assert validate_reading(reading, appliances) == []


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_missing_value(reading, appliances, field):
    del reading[field]
    assert f"Missing value: {field}." in validate_reading(reading, appliances)


@pytest.mark.parametrize("field, value, message", [
    ("voltage", -230, "voltage cannot be negative"),
    ("current", -1, "current cannot be negative"),
    ("energy_kwh", -0.1, "energy_kwh cannot be negative"),
    ("voltage", "230", "voltage must be a number"),
    ("current", float("nan"), "current must be a number"),
    ("power", float("inf"), "power must be a number"),
    ("power", True, "power must be a number"),
    ("voltage", 900, "voltage is above"),
    ("power", 500, "power does not match"),
    ("power", 99999, "impossibly high"),
    ("energy_kwh", 5, "energy_kwh does not match"),
    ("interval_seconds", 0, "interval_seconds"),
    ("interval_seconds", 99999, "interval_seconds"),
    ("status", "on", "status must be"),
    ("appliance_id", "A999", "Unknown appliance_id"),
    ("appliance_id", ["A002"], "Unknown appliance_id"),
    ("household_id", "H999", "household_id"),
    ("reading_time", "yesterday", "reading_time"),
    ("reading_time", datetime(2026, 11, 1), "time zone"),
    ("reading_time", datetime.now(timezone.utc) + timedelta(days=1), "future")])
def test_wrong_value_gives_a_clear_message(reading, appliances, field, value, message):
    reading[field] = value
    assert message in " ".join(validate_reading(reading, appliances))


def test_something_that_is_not_a_reading(appliances):
    assert validate_reading("hello", appliances)


@pytest.fixture(scope="module")
def csv():
    return pd.read_csv(config.CSV_PATH)


def test_project_dataset_is_valid(csv):
    assert len(csv) == 69120
    assert validate_csv(csv) == []


def test_dataset_problems_are_found(csv):
    first = csv.head(50)
    assert "duplicate" in " ".join(validate_csv(pd.concat([first, first.iloc[[3]]])))
    assert "missing" in " ".join(validate_csv(first.assign(power=first["power"].where(first.index != 2))))
    assert "negative" in " ".join(validate_csv(first.assign(voltage=-230.0)))
    assert "energy does not match" in " ".join(validate_csv(first.assign(energy_kwh=first["energy_kwh"] + 0.01)))
    assert "cost does not match" in " ".join(validate_csv(first.assign(estimated_cost=5.0)))
    assert "timestamp" in " ".join(validate_csv(first.assign(timestamp="not a date")))
    assert validate_csv(first.drop(columns="power")) == ["The CSV columns are not the 14 expected columns."]
