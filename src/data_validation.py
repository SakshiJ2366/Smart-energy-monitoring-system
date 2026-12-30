"""Checks readings before they are stored. Nothing here changes the data."""
import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from src.energy_calculation import calculate_energy, calculate_power

REQUIRED_FIELDS = ["household_id", "appliance_id", "reading_time", "interval_seconds",
                   "voltage", "current", "power", "energy_kwh", "status"]
NUMBER_FIELDS = ["interval_seconds", "voltage", "current", "power", "energy_kwh"]
CSV_COLUMNS = ["household_id", "household_name", "flat_number", "timestamp", "appliance_id",
               "appliance_name", "voltage", "current", "power", "energy_kwh", "daily_usage_hours",
               "electricity_rate", "estimated_cost", "status"]

MAX_VOLTAGE = 300          # V, well above a normal 230 V supply
MAX_INTERVAL = 3600        # seconds
IMPOSSIBLE_POWER = 3       # times the appliance's normal maximum
CLOCK_ALLOWANCE = timedelta(minutes=5)


def validate_reading(reading, appliances):
    """Check one incoming reading and return a list of problems (empty means valid).

    appliances: {appliance_id: row from the appliances table}
    """
    if not isinstance(reading, dict):
        return ["The reading is not a set of named values."]
    missing = [f for f in REQUIRED_FIELDS if reading.get(f) is None or reading.get(f) == ""]
    if missing:
        return [f"Missing value: {', '.join(missing)}."]

    errors = []
    for field in NUMBER_FIELDS:
        value = reading[field]
        # bool is a kind of int in Python, so it must be excluded by hand.
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(f"{field} must be a number.")
        elif value < 0:
            errors.append(f"{field} cannot be negative ({value}).")
    if reading["status"] not in ("ON", "OFF"):
        errors.append("status must be ON or OFF.")

    when = reading["reading_time"]
    if not isinstance(when, datetime) or when.tzinfo is None:
        errors.append("reading_time must be a date and time with a time zone.")
    elif when > datetime.now(timezone.utc) + CLOCK_ALLOWANCE:
        errors.append("reading_time is in the future.")

    appliance = appliances.get(reading["appliance_id"]) if isinstance(reading["appliance_id"], str) else None
    if appliance is None:
        errors.append("Unknown appliance_id.")
    elif reading["household_id"] != appliance["household_id"]:
        errors.append("household_id is unknown or does not own this appliance.")
    if errors:
        return errors       # the calculations below need valid values

    seconds = reading["interval_seconds"]
    if seconds != int(seconds) or not 1 <= seconds <= MAX_INTERVAL:
        errors.append(f"interval_seconds must be a whole number from 1 to {MAX_INTERVAL}.")
    if reading["voltage"] > MAX_VOLTAGE:
        errors.append(f"voltage is above {MAX_VOLTAGE} V.")
    if reading["power"] > appliance["max_power_w"] * IMPOSSIBLE_POWER:
        errors.append("power is impossibly high for this appliance.")

    # Recalculate power and energy. Small rounding differences are allowed.
    factor = appliance["power_factor_on" if reading["status"] == "ON" else "power_factor_off"]
    power = calculate_power(reading["voltage"], reading["current"], factor)
    if abs(power - reading["power"]) > max(0.5, power * 0.01):
        errors.append(f"power does not match voltage x current x power factor (expected {power:.2f} W).")
    energy = calculate_energy(reading["power"], seconds)
    if abs(energy - reading["energy_kwh"]) > max(0.000002, energy * 0.01):
        errors.append(f"energy_kwh does not match power x time (expected {energy:.6f} kWh).")
    return errors


def validate_csv(df):
    """Check the historical dataset and return a list of problems."""
    if list(df.columns) != CSV_COLUMNS:
        return ["The CSV columns are not the 14 expected columns."]
    errors = []

    def report(bad, message):
        if (count := int(np.sum(bad))):
            errors.append(f"{count} rows: {message}")

    report(df.isna().any(axis=1), "missing value")
    report(pd.to_datetime(df["timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce").isna(), "invalid timestamp")
    report(df.duplicated(["appliance_id", "timestamp"]), "duplicate reading for the same appliance and time")
    report(~df["status"].isin(["ON", "OFF"]), "status is not ON or OFF")
    numbers = ["voltage", "current", "power", "energy_kwh", "electricity_rate", "estimated_cost"]
    values = df[numbers].apply(pd.to_numeric, errors="coerce")
    report((df[numbers].notna() & values.isna()).any(axis=1), "text where a number is expected")
    report((values < 0).any(axis=1), "negative value")
    # Allow only the rounding used in the file: 6 decimal places.
    report((values["energy_kwh"] - values["power"] * 300 / 3.6e6).abs() > 1e-6, "energy does not match power x 5 minutes")
    report((values["estimated_cost"] - values["energy_kwh"] * values["electricity_rate"]).abs() > 1e-6,
           "cost does not match energy x rate")
    return errors
