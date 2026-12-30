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
cols[0].metric("Total energy", f"{daily['energy_kwh'].sum():,.2f} kWh")
cols[1].metric("Estimated bill", ui.rupees(daily["cost"].sum()))
cols[2].metric("Average per day", f"{complete['energy_kwh'].mean():.2f} kWh",
               help="Uses only days with at least 20 hours of readings.")
cols[3].metric("Highest day", f"{top['energy_kwh']:.2f} kWh", help=ui.day(top["summary_date"]))
cols = st.columns(4)
cols[0].metric("Household", home["household_name"])
cols[1].metric("Flat", home["flat_number"])
cols[2].metric("Appliances", data["appliance_id"].nunique())
cols[3].metric("Days with readings", len(daily))
st.markdown(f"**Monitoring period:** {ui.day(start)} to {ui.day(end)}  \n"
            f"**Highest consumption day:** {ui.day(top['summary_date'])}  \n"
            f"**Latest reading:** {ui.day(latest)}, {latest:%H:%M:%S} (Indian time)")

ui.daily_chart(daily, "energy_kwh", "Daily energy consumption", "kWh")
left, right = st.columns(2)
with left:
    ui.appliance_chart(totals, "energy_kwh", "Energy by appliance", "kWh")
with right:
    hourly = ui.load("get_hourly_energy", home["household_id"], start, end, tuple(data["appliance_id"].unique()))
    fig = go.Figure(go.Bar(x=hourly["hour"], y=hourly["energy_kwh"] / len(daily), marker_color=ui.BLUE,
                           hovertemplate="%{x}:00<br>%{y:.2f} kWh<extra></extra>"))
    fig.update_xaxes(title="Hour of the day", dtick=3)
    ui.show(fig, "Average use in each hour", "Energy (kWh)")

counts = ui.load("get_source_counts", home["household_id"]).set_index("source")["readings"]
st.caption(f"Stored readings: {counts.get('simulated_csv', 0):,} from the simulated CSV and "
           f"{counts.get('wokwi', 0):,} from the Wokwi ESP32 simulation.")
