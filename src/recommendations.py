"""Energy-saving suggestions, each based on the stored readings.

Savings are estimates for 30 days. Any assumption is stated in the reason text.
"""
from src import data_processing as dp

MIN_SAVING_KWH = 0.5          # ignore suggestions that would save almost nothing
BIG_SHARE = 0.25              # an appliance using over 25% of the energy is a main user
FAN_SAVING = 0.5              # assumed saving of a BLDC fan over an ordinary fan
NOT_SWITCHABLE = {"Refrigerator"}   # must stay powered, so its standby use is not avoidable


def generate_recommendations(summary, readings, alerts, appliances, rate):
    """Return a list of suggestions, largest saving first."""
    summary = dp.complete_days(summary)
    if summary.empty:
        return []
    days = summary["summary_date"].nunique()
    month = 30 / days                       # scales totals to 30 days
    totals = dp.appliance_totals(summary).set_index("appliance_name")
    ids = {a["appliance_name"]: key for key, a in appliances.items()}
    home = totals["energy_kwh"].sum()
    items = []

    def add(name, title, reason, saving):
        if saving >= MIN_SAVING_KWH:
            items.append({"appliance_id": ids.get(name), "title": title, "reason": reason,
                          "saving_kwh": round(saving, 2), "saving_cost": round(saving * rate, 2)})

    def average_kw(name):
        on = readings[(readings["appliance_name"] == name) & (readings["status"] == "ON")]
        return on["power_w"].mean() / 1000 if len(on) else 0

    def one_hour_less(name, title, extra=""):
        hours = totals["usage_hours"].get(name, 0) / days
        if hours > 1:
            share = totals["energy_kwh"][name] / home
            add(name, title, f"Average use was {hours:.1f} hours a day, taking {share:.0%} of all electricity. "
                             f"The saving is for one hour less each day.{extra}", average_kw(name) * 30)

    one_hour_less("Air Conditioner", "Run the air conditioner for one hour less each day",
                  " A timer that switches it off before you wake up is an easy way to do this.")
    one_hour_less("Lights", "Switch off lights in empty rooms")
    one_hour_less("Television", "Switch off the television when nobody is watching")

    # Main users other than the AC, which already has its own suggestion.
    for name, row in totals.iterrows():
        if name != "Air Conditioner" and row["energy_kwh"] / home > BIG_SHARE:
            add(name, f"Keep a close watch on the {name.lower()}",
                f"It used {row['energy_kwh'] / home:.0%} of all electricity. The saving assumes 10% less use.",
                row["energy_kwh"] * month * 0.1)

    # Avoidable standby: small power drawn while an appliance is OFF.
    standby = readings[(readings["status"] == "OFF") & (readings["power_w"] > 0)
                       & ~readings["appliance_name"].isin(NOT_SWITCHABLE)]
    if len(standby):
        energy = standby.groupby("appliance_name")["energy_kwh"].sum().sort_values(ascending=False)
        add(None, "Switch appliances off at the wall when not in use",
            f"{', '.join(energy.index)} used {energy.sum():.2f} kWh while switched off (standby power).",
            energy.sum() * month)

    if totals["usage_hours"].get("Fan", 0) / days > 8:
        add("Fan", "Choose an energy-efficient (BLDC) fan when you replace the fan",
            f"The fan ran for {totals['usage_hours']['Fan'] / days:.1f} hours a day. The saving assumes a BLDC fan "
            f"uses about half the electricity.", totals["energy_kwh"]["Fan"] * month * FAN_SAVING)

    # Energy above a typical day on the days when an appliance ran far too long.
    # A hot day alone does not count, so the AC needs an "unexpected use" alert.
    for name, kind, title in [
            ("Water Heater", "excessive_runtime", "Put a timer on the water heater"),
            ("Refrigerator", "excessive_runtime", "Check the refrigerator door seal and cooling"),
            ("Air Conditioner", "unexpected_usage", "Do not leave the air conditioner on when nobody is home")]:
        dates = {a["alert_date"] for a in alerts if a["alert_type"] == kind and a["appliance_id"] == ids.get(name)}
        rows = summary[summary["appliance_name"] == name]
        bad = rows["summary_date"].dt.date.isin(dates)
        if bad.any():
            extra = (rows["energy_kwh"][bad] - rows["energy_kwh"].median()).clip(lower=0).sum()
            when = ", ".join(f"{d.day} {d:%B %Y}" for d in sorted(dates))
            add(name, title, f"Unusual use on {when} added about {extra:.2f} kWh above normal.", extra * month)

    return sorted(items, key=lambda r: -r["saving_kwh"])
