"""Page 5: unusual electricity use, found by src/alerts.py."""
import pandas as pd
import streamlit as st

from src import dashboard_ui as ui

TYPES = {"high_daily_consumption": "High daily consumption", "high_appliance_consumption": "High appliance consumption",
         "excessive_runtime": "Ran too long", "unexpected_usage": "Used at an unusual time",
         "power_above_maximum": "Power above maximum"}

home = ui.household_filter()
_, start, end = ui.summary_filters(home, appliances=False)
ui.header("Alerts", f"{ui.day(start)} to {ui.day(end)}.")
alerts = ui.load("get_alerts", home["household_id"])
alerts = alerts[alerts["alert_date"].between(pd.Timestamp(start), pd.Timestamp(end))]

cols = st.container(key="severity_counts").columns(3)
for col, level in zip(cols, ui.SEVERITY_ICONS):
    col.metric(f"{ui.SEVERITY_ICONS[level]} {level}", int((alerts["severity"] == level).sum()), border=True)

left, right = st.columns(2)
levels = left.multiselect("Severity", list(ui.SEVERITY_ICONS), placeholder="All severities")
names = right.multiselect("Appliance", sorted(alerts["appliance_name"].unique()), placeholder="All appliances")
if levels:
    alerts = alerts[alerts["severity"].isin(levels)]
if names:
    alerts = alerts[alerts["appliance_name"].isin(names)]

if alerts.empty:
    st.success("No alerts for these filters.")
for i, a in enumerate(alerts.itertuples()):
    if i % 2 == 0:
        row = st.columns(2)
    with row[i % 2], ui.card(f"{a.severity.lower()}_{a.Index}"):
        st.markdown(f"{ui.SEVERITY_ICONS[a.severity]} **{a.severity}: {a.appliance_name}, {ui.day(a.alert_date)}** · "
                    f"{TYPES.get(a.alert_type, a.alert_type)}")
        st.write(a.reason)
        st.caption(f"What to do: {a.recommended_action}")

with st.expander("How alerts are chosen"):
    st.markdown("""
- **High daily consumption:** the home used more than 1.5 times a typical (median) day.
- **High appliance consumption:** an appliance used more than twice its typical day, and at least 1 kWh extra.
- **Ran too long:** it ran without a break for longer than its limit. Normal refrigerator cycles last under
  30 minutes, and its limit is 2 hours, so they do not raise alerts.
- **Used at an unusual time:** it was on for 2 hours or more at times when it is almost never used.
- **Power above maximum:** a reading was above the appliance's normal maximum power.
""")
