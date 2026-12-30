"""Page 3: compare the appliances."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import dashboard_ui as ui
from src import data_processing as dp

home = ui.household_filter()
data, start, end = ui.summary_filters(home)
ui.header("Appliance Analysis", f"{ui.day(start)} to {ui.day(end)}.")

totals = dp.appliance_totals(data)
top = totals.iloc[0]
share = top["energy_kwh"] / totals["energy_kwh"].sum() if totals["energy_kwh"].sum() else 0
cols = st.columns(3)
cols[0].metric("Highest energy user", top["appliance_name"], border=True, icon=":material/trending_up:")
cols[1].metric("Its energy", f"{top['energy_kwh']:,.2f} kWh", border=True, icon=":material/bolt:")
cols[2].metric("Its share of the selected appliances", f"{share:.1%}", border=True, icon=":material/pie_chart:")

left, right = st.columns(2)
with left:
    ui.appliance_chart(totals, "energy_kwh", "Energy by appliance", "kWh")
with right:
    ui.appliance_chart(totals, "cost", "Cost by appliance", "₹")

totals["hours_per_day"] = totals["usage_hours"] / totals["days"]
ui.appliance_chart(totals, "hours_per_day", "Average hours on per day", "hours")
st.caption("Refrigerator hours count only the time its compressor is running.")

fig = go.Figure()
for appliance_id, rows in data.groupby("appliance_id"):
    fig.add_bar(x=rows["summary_date"], y=rows["energy_kwh"], name=rows["appliance_name"].iloc[0],
                marker=dict(color=ui.APPLIANCE_COLOURS.get(appliance_id, ui.GREY), line=dict(color="white", width=1)),
                hovertemplate="%{x|%d %b}: %{y:.2f} kWh<extra>%{fullData.name}</extra>")
fig.update_layout(barmode="stack")
ui.show(fig, "Daily trend by appliance", "Energy (kWh)", height=420)
st.caption("Use the appliance filter in the sidebar to look at one appliance at a time.")

st.subheader("Comparison table")
st.dataframe(pd.DataFrame({
    "Appliance": totals["appliance_name"], "Energy (kWh)": totals["energy_kwh"].round(2), "Cost (₹)": totals["cost"].round(2),
    "Hours per day": totals["hours_per_day"].round(1), "Total hours": totals["usage_hours"].round(1),
}), hide_index=True, width="stretch")
