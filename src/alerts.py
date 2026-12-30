"""Finds unusual electricity use. The limits below can be changed in one place."""
from src import data_processing as dp

DAILY_HIGH = 1.5              # whole-home day above this many times a typical (median) day
APPLIANCE_HIGH = 2.0          # appliance day above this many times its own median day ...
APPLIANCE_EXTRA_KWH = 1.0     # ... and at least this much more energy
UNUSUAL_HOUR_SHARE = 0.05     # an hour is unusual if used on 5% or fewer of similar days
UNUSUAL_MIN_HOURS = 2.0       # ignore short use at unusual times
UNUSUAL_BASELINE_DAYS = 9     # other similar days needed before judging the hours of use
MIN_BASELINE_DAYS = 7         # days of history needed before comparing

ACTIONS = {
    "high_daily_consumption": "Look at the Appliance Analysis page for this date to see what used the most.",
    "high_appliance_consumption": "Check whether this extra use was needed. If it was not, have the appliance checked.",
    "excessive_runtime": "Check that it was not left on by mistake. If it was not, have it inspected.",
    "unexpected_usage": "Check whether someone was using it. If not, switch it off or add a timer.",
    "power_above_maximum": "Switch it off and have the appliance and its wiring checked.",
}


def _severity(value, medium, high):
    return "High" if value >= high else "Medium" if value >= medium else "Low"


def _alert(date, appliance_id, kind, severity, reason):
    return {"alert_date": date.date(), "appliance_id": appliance_id, "alert_type": kind,
            "severity": severity, "reason": reason, "recommended_action": ACTIONS[kind]}


def detect_alerts(summary, readings, appliances):
    """Return a list of alerts.

    summary: daily summary rows, readings: raw readings, appliances: {id: details}.
    """
    if summary.empty:
        return []
    return (_daily_alerts(summary) + _appliance_alerts(summary, appliances)
            + _runtime_alerts(readings, appliances) + _unexpected_alerts(summary, readings, appliances)
            + _power_alerts(summary, appliances))


def _daily_alerts(summary):
    """Whole-home days far above a typical day."""
    typical = dp.household_daily(dp.complete_days(summary))["energy_kwh"]
    if len(typical) < MIN_BASELINE_DAYS:
        return []
    median, found = typical.median(), []
    for day in dp.household_daily(summary).itertuples():
        if day.energy_kwh > DAILY_HIGH * median:
            ratio = day.energy_kwh / median
            found.append(_alert(day.summary_date, None, "high_daily_consumption", _severity(ratio, 1.75, 2.0),
                f"The home used {day.energy_kwh:.2f} kWh, {ratio:.1f} times a typical day ({median:.2f} kWh)."))
    return found


def _appliance_alerts(summary, appliances):
    """Appliances far above their own typical day. This finds faults that daily totals hide."""
    found = []
    for appliance_id, days in summary.groupby("appliance_id"):
        typical = dp.complete_days(days)["energy_kwh"]
        if len(typical) < MIN_BASELINE_DAYS:
            continue
        median = typical.median()
        for day in days.itertuples():
            if day.energy_kwh > APPLIANCE_HIGH * median and day.energy_kwh - median >= APPLIANCE_EXTRA_KWH:
                ratio = day.energy_kwh / median if median else float("inf")
                found.append(_alert(day.summary_date, appliance_id, "high_appliance_consumption", _severity(ratio, 2.5, 4),
                    f"{appliances[appliance_id]['appliance_name']} used {day.energy_kwh:.2f} kWh. "
                    f"A typical day is {median:.2f} kWh."))
    return found


def _runtime_alerts(readings, appliances):
    """Unbroken runs longer than the appliance's limit.

    Normal refrigerator compressor runs last under 30 minutes and its limit is
    2 hours, so ordinary cycling never raises an alert.
    """
    longest = {}
    for run in dp.continuous_runs(readings).itertuples():
        key = (run.appliance_id, run.start.date())
        if run.hours > appliances[run.appliance_id]["max_continuous_hours"] and \
                (key not in longest or run.hours > longest[key].hours):
            longest[key] = run
    found = []
    for (appliance_id, _), run in longest.items():
        limit = appliances[appliance_id]["max_continuous_hours"]
        found.append(_alert(run.start, appliance_id, "excessive_runtime", _severity(run.hours / limit, 1.25, 2),
            f"{appliances[appliance_id]['appliance_name']} ran for {run.hours:.1f} hours without a break, "
            f"starting at {run.start:%H:%M}. Its limit is {limit:g} hour{'' if limit == 1 else 's'}."))
    return found


def _unexpected_alerts(summary, readings, appliances):
    """Use at hours when the appliance is almost never on.

    Weekdays are compared with weekdays, and weekends with weekends.
    """
    use = dp.hourly_usage(readings)
    days = dp.complete_days(summary)[["appliance_id", "summary_date"]].rename(columns={"summary_date": "date"})
    for frame in (use, days):
        frame["weekend"] = frame["date"].dt.day_of_week >= 5
    base = use.merge(days[["appliance_id", "date"]])
    total = days.groupby(["appliance_id", "weekend"])["date"].nunique().rename("total")
    used = base[base["on_hours"] > 0].groupby(["appliance_id", "weekend", "hour"])["date"].nunique().rename("used")

    use = use[use["on_hours"] > 0].merge(total.reset_index()).merge(used.reset_index(), how="left").fillna({"used": 0})
    # Compare each day with the OTHER days, so an unusual day is not part of its own baseline.
    own = use.merge(days[["appliance_id", "date"]], how="left", indicator=True)["_merge"].eq("both").to_numpy().astype(int)
    others = use["total"] - own
    use = use[(others >= UNUSUAL_BASELINE_DAYS) & ((use["used"] - own) <= UNUSUAL_HOUR_SHARE * others)]
    found = []
    for (appliance_id, date), hours in use.groupby(["appliance_id", "date"]):
        amount = hours["on_hours"].sum()
        if amount >= UNUSUAL_MIN_HOURS:
            kind = "weekend days" if hours["weekend"].iloc[0] else "weekdays"
            found.append(_alert(date, appliance_id, "unexpected_usage", _severity(amount, 3, 6),
                f"{appliances[appliance_id]['appliance_name']} was on for {amount:.1f} hours between "
                f"{hours['hour'].min():02d}:00 and {hours['hour'].max() + 1:02d}:00, "
                f"when it is almost never used on {kind}."))
    return found


def _power_alerts(summary, appliances):
    """Power above the appliance's normal maximum, which can mean a fault."""
    found = []
    for day in summary.itertuples():
        limit = appliances[day.appliance_id]["max_power_w"]
        if day.max_power_w > limit:
            found.append(_alert(day.summary_date, day.appliance_id, "power_above_maximum",
                _severity(day.max_power_w / limit, 1.05, 1.2),
                f"{day.appliance_name} reached {day.max_power_w:,.0f} W. Its normal maximum is {limit:,.0f} W."))
    return found
