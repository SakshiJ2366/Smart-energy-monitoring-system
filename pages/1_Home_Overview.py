"""Page 1: the main figures for the household."""
import plotly.graph_objects as go
import streamlit as st

from src import dashboard_ui as ui
from src import data_processing as dp

home = ui.household_filter()
data, start, end = ui.summary_filters(home)
ui.header("Home Overview", f"{home['household_name']}, Flat {home['flat_number']} ({home['household_id']}).")

daily = dp.household_daily(data)
totals = dp.appliance_totals(data)
complete = dp.household_daily(dp.complete_days(data)) if len(dp.complete_days(data)) else daily
top = daily.loc[daily["energy_kwh"].idxmax()]
latest = ui.load("get_latest_readings", home["household_id"])["reading_time"].max()

cols = st.columns(4)
cols[0].metric("Total energy", f"{daily['energy_kwh'].sum():,.2f} kWh", border=True, icon=":material/bolt:")
cols[1].metric("Estimated bill", ui.rupees(daily["cost"].sum()), border=True, icon=":material/payments:")
cols[2].metric("Average per day", f"{complete['energy_kwh'].mean():.2f} kWh",
               help="Uses only days with at least 20 hours of readings.", border=True, icon=":material/calendar_today:")
cols[3].metric("Highest day", f"{top['energy_kwh']:.2f} kWh", help=ui.day(top["summary_date"]), border=True, icon=":material/trending_up:")

left, right = st.columns([2, 1])
with left:
    # The highest day stands out in orange.
    colours = [ui.ORANGE if d == top["summary_date"] else ui.BLUE for d in daily["summary_date"]]
    ui.daily_chart(daily, "energy_kwh", "Daily energy consumption", "kWh", colours)
with right:
    ui.appliance_chart(totals, "energy_kwh", "Energy by appliance", "kWh")

left, right = st.columns([2, 1])
with left:
    hourly = ui.load("get_hourly_energy", home["household_id"], start, end, tuple(data["appliance_id"].unique()))
    fig = go.Figure(go.Bar(x=hourly["hour"], y=hourly["energy_kwh"] / len(daily), marker_color=ui.BLUE,
                           hovertemplate="%{x}:00<br>%{y:.2f} kWh<extra></extra>"))
    fig.update_xaxes(title="Hour of the day", dtick=3)
    ui.show(fig, "Average use in each hour", "Energy (kWh)")
with right, ui.card("details"):
    st.subheader("Home details", anchor=False)
    details = {"Household": home["household_name"], "Flat": home["flat_number"], "Appliances": data["appliance_id"].nunique(),
               "Days with readings": len(daily), "Period": f"{ui.day(start)} to {ui.day(end)}",
               "Highest day": ui.day(top["summary_date"]), "Latest reading": f"{ui.day(latest)}, {latest:%H:%M}"}
    for label, value in details.items():
        name, text = st.columns([2, 3])
        name.caption(label)
        text.markdown(f"**{value}**")

counts = ui.load("get_source_counts", home["household_id"]).set_index("source")["readings"]
st.caption(f"Stored readings: {counts.get('simulated_csv', 0):,} from the simulated CSV and "
           f"{counts.get('wokwi', 0):,} from the Wokwi ESP32 simulation.")
