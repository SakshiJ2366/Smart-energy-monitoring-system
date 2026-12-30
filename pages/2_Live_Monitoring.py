"""Page 2: the newest readings. Never presents old data as live."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import dashboard_ui as ui

LIVE_SECONDS = 60       # a Wokwi reading older than this is not live
SOURCES = {"wokwi": "Wokwi ESP32 simulation", "simulated_csv": "Simulated CSV"}

home = ui.household_filter()
ui.header("Live Monitoring", f"{home['household_name']}, Flat {home['flat_number']}.")
appliances = ui.load("get_appliances", home["household_id"])
chosen = st.sidebar.selectbox("Appliance", list(appliances), index=min(1, len(appliances) - 1), key="filter_live_appliance",
                              format_func=lambda a: appliances[a]["appliance_name"])
hours = st.sidebar.select_slider("Chart period (hours)", [1, 3, 6, 12, 24, 72], value=24, key="filter_hours")
refresh = st.sidebar.toggle("Refresh every 5 seconds", key="filter_refresh")


@st.fragment(run_every="5s" if refresh else None)
def live_view():
    latest = ui.load("get_latest_readings", home["household_id"], cached=False)
    if latest.empty:
        st.info("No readings are stored yet.")
        return
    age = (pd.Timestamp.now(tz="UTC") - latest["reading_time"]).dt.total_seconds()
    live = latest[(latest["source"] == "wokwi") & (age <= LIVE_SECONDS)]
    newest = latest["reading_time"].max()
    if len(live):
        st.success("Receiving live readings from the **Wokwi ESP32 simulation**. These are not real measurements.", icon=":material/sensors:")
    else:
        source = SOURCES[latest.loc[latest["reading_time"].idxmax(), "source"]]
        st.warning(f"**No live connection.** Showing the last stored readings instead, from {ui.day(newest)} at "
                   f"{newest:%H:%M:%S}. Source: {source}.", icon=":material/pause_circle:")

    row = latest[latest["appliance_id"] == chosen]
    if row.empty:
        st.info("This appliance has no readings yet.")
        return
    row = row.iloc[0]
    st.subheader(row["appliance_name"])
    cols = st.columns(5)
    cols[0].metric("Voltage", f"{row['voltage']:.1f} V", border=True, icon=":material/electric_meter:")
    cols[1].metric("Current", f"{row['current_a']:.3f} A", border=True, icon=":material/electric_bolt:")
    cols[2].metric("Power", f"{row['power_w']:,.0f} W", border=True, icon=":material/speed:")
    cols[3].metric("Energy", f"{row['energy_kwh'] * 1000:,.2f} Wh", help=f"Used in this {row['interval_seconds']}-second reading.", border=True, icon=":material/bolt:")
    cols[4].metric("Status", row["status"], border=True, icon=":material/power_settings_new:")

    recent = ui.load("get_recent_readings", home["household_id"], chosen, hours, cached=False)
    # Leave a break in the line where readings are missing, instead of joining across it.
    gap = recent["reading_time"].diff().dt.total_seconds() > 2 * recent["interval_seconds"]
    breaks = recent.loc[gap, ["reading_time"]] - pd.Timedelta(seconds=1)
    line = pd.concat([recent, breaks]).sort_values("reading_time")
    fig = go.Figure(go.Scatter(x=line["reading_time"], y=line["power_w"], mode="lines", line=dict(color=ui.BLUE, width=2),
                               connectgaps=False, hovertemplate="%{x|%d %b %H:%M:%S}<br>%{y:,.1f} W<extra></extra>"))
    ui.show(fig, f"Power over the last {hours} hours of readings", "Power (W)")

    st.subheader("Latest reading of every appliance")
    st.dataframe(pd.DataFrame({
        "Appliance": latest["appliance_name"], "Status": latest["status"], "Power (W)": latest["power_w"],
        "Voltage (V)": latest["voltage"], "Current (A)": latest["current_a"],
        "Time": latest["reading_time"].dt.strftime("%d %b %Y %H:%M:%S"), "Source": latest["source"].map(SOURCES),
    }), hide_index=True, width="stretch")


live_view()
