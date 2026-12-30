import pandas as pd
import pytest

from src.alerts import detect_alerts
from src.recommendations import generate_recommendations

DAYS = pd.date_range("2026-10-01", periods=14, tz="Asia/Kolkata")


def make_data(appliances, extra=None):
    """Two weeks of readings every 10 minutes.

    AC: 22:00 to 24:00 each night at 1000 W. Refrigerator: 20 minutes on, 20 minutes off.
    extra: (appliance_id, day number, first hour, last hour, watts) for one unusual event.
    """
    times = pd.date_range(DAYS[0], periods=14 * 144, freq="10min")
    frames = []
    for appliance_id, details in appliances.items():
        df = pd.DataFrame({"reading_time": times, "appliance_id": appliance_id,
                           "appliance_name": details["appliance_name"], "interval_seconds": 600})
        cycle = (df.index // 2) % 2 == 0
        on = pd.Series(cycle, df.index) if appliance_id == "A005" else df["reading_time"].dt.hour >= 22
        df["power_w"] = on * (140.0 if appliance_id == "A005" else 1000.0)
        if extra and extra[0] == appliance_id:
            _, number, first, last, watts = extra
            inside = (df["reading_time"].dt.normalize() == DAYS[number]) & df["reading_time"].dt.hour.between(first, last - 1)
            df.loc[inside, "power_w"] = watts
        df["status"] = (df["power_w"] > 0).map({True: "ON", False: "OFF"})
        df["energy_kwh"] = df["power_w"] / 6000
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def summarise(readings):
    df = readings.assign(summary_date=readings["reading_time"].dt.tz_localize(None).dt.normalize(),
                         on=readings["interval_seconds"].where(readings["status"] == "ON", 0) / 3600)
    result = df.groupby(["summary_date", "appliance_id", "appliance_name"], as_index=False).agg(
        energy_kwh=("energy_kwh", "sum"), usage_hours=("on", "sum"), max_power_w=("power_w", "max"),
        monitored_hours=("interval_seconds", lambda s: s.sum() / 3600))
    return result.assign(cost=result["energy_kwh"] * 8)


def alerts_for(appliances, extra=None):
    readings = make_data(appliances, extra)
    return detect_alerts(summarise(readings), readings, appliances)


def test_normal_use_and_refrigerator_cycles_raise_nothing(appliances):
    assert alerts_for(appliances) == []


def test_no_readings(appliances):
    empty = make_data(appliances).head(0)
    assert detect_alerts(summarise(empty), empty, appliances) == []


def test_ac_left_on_all_day(appliances):
    alerts = alerts_for(appliances, ("A002", 7, 8, 18, 1000))
    kinds = {a["alert_type"] for a in alerts}
    assert kinds == {"high_daily_consumption", "high_appliance_consumption", "excessive_runtime", "unexpected_usage"}
    assert {a["alert_date"] for a in alerts} == {DAYS[7].date()}


def test_refrigerator_running_without_a_break(appliances):
    alerts = alerts_for(appliances, ("A005", 5, 8, 20, 140))
    run = next(a for a in alerts if a["alert_type"] == "excessive_runtime")
    assert run["appliance_id"] == "A005" and run["severity"] == "High"


def test_power_above_maximum(appliances):
    alerts = alerts_for(appliances, ("A005", 5, 8, 9, 400))
    assert [(a["alert_type"], a["severity"]) for a in alerts] == [("power_above_maximum", "High")]


def test_a_gap_in_the_readings_ends_a_run(appliances):
    """Two short runs must not be joined across missing readings."""
    df = make_data(appliances).query("appliance_id == 'A005'").head(20).assign(status="ON")
    df = df[~df["reading_time"].dt.hour.eq(1)]
    assert not [a for a in detect_alerts(summarise(df), df, appliances) if a["alert_type"] == "excessive_runtime"]


def test_recommendations_use_the_readings(appliances):
    readings = make_data(appliances)
    tips = generate_recommendations(summarise(readings), readings, [], appliances, 8)
    ac = next(t for t in tips if t["appliance_id"] == "A002")
    assert ac["saving_kwh"] == pytest.approx(30)      # 1 kW for one hour on 30 days
    assert ac["saving_cost"] == pytest.approx(240)
