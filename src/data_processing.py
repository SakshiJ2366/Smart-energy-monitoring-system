"""Pandas helpers shared by the alerts, recommendations and dashboard."""
import pandas as pd

# A day counts as complete when readings cover at least this many hours. Partly
# recorded days (such as a short ESP32 session) must not distort the averages.
COMPLETE_DAY_HOURS = 20


def complete_days(summary):
    """Keep only the appliance-days with (nearly) a full day of readings."""
    return summary[summary["monitored_hours"] >= COMPLETE_DAY_HOURS]


def household_daily(summary):
    """Add the appliances together to get one row per day."""
    return summary.groupby("summary_date", as_index=False).agg(
        energy_kwh=("energy_kwh", "sum"), cost=("cost", "sum"), monitored_hours=("monitored_hours", "min"))


def appliance_totals(summary):
    """Total energy, cost and hours for each appliance, highest energy first."""
    return summary.groupby(["appliance_id", "appliance_name"], as_index=False).agg(
        energy_kwh=("energy_kwh", "sum"), cost=("cost", "sum"), usage_hours=("usage_hours", "sum"),
        days=("summary_date", "nunique")).sort_values("energy_kwh", ascending=False, ignore_index=True)


def continuous_runs(readings):
    """Find each unbroken ON period: one row per run with its start, hours and energy.

    A run ends when the appliance goes OFF or when readings stop arriving.
    """
    df = readings.sort_values(["appliance_id", "reading_time"])
    on = df["status"].eq("ON")
    gap = df.groupby("appliance_id")["reading_time"].diff().dt.total_seconds()
    allowed = df[["interval_seconds"]].assign(
        previous=df.groupby("appliance_id")["interval_seconds"].shift()).max(axis=1) * 2
    new_run = on.ne(on.groupby(df["appliance_id"]).shift()) | gap.isna() | (gap > allowed)
    runs = df[on].groupby(["appliance_id", new_run.cumsum()[on]]).agg(
        start=("reading_time", "first"), seconds=("interval_seconds", "sum"), energy_kwh=("energy_kwh", "sum"))
    runs["hours"] = runs.pop("seconds") / 3600
    return runs.reset_index("appliance_id").reset_index(drop=True)


def hourly_usage(readings):
    """Hours ON for every appliance, date and hour of day."""
    df = readings[["appliance_id", "reading_time", "interval_seconds", "status"]].copy()
    df["date"] = df["reading_time"].dt.tz_localize(None).dt.normalize()
    df["hour"] = df["reading_time"].dt.hour
    df["on_hours"] = df["interval_seconds"].where(df["status"].eq("ON"), 0) / 3600
    return df.groupby(["appliance_id", "date", "hour"], as_index=False)["on_hours"].sum()
