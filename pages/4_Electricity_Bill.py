"""Page 4: the estimated bill, with a rate the user can change."""
import streamlit as st

from src import dashboard_ui as ui
from src import data_processing as dp
from src import database as db
from src.energy_calculation import calculate_cost

home = ui.household_filter()
data, start, end = ui.summary_filters(home)
ui.header("Electricity Bill", f"Estimate for {ui.day(start)} to {ui.day(end)}.")

left, right = st.columns([1, 2], vertical_alignment="bottom")
rate = left.number_input("Electricity rate (₹ per kWh)", min_value=0.0, max_value=100.0, step=0.5,
                         value=float(home["electricity_rate"]))
if rate != home["electricity_rate"]:
    if right.button("Save as the household rate"):
        try:
            with db.connect() as conn:
                db.set_electricity_rate(conn, home["household_id"], rate)
        except db.DatabaseError as error:
            st.error(str(error))
            st.stop()
        st.cache_data.clear()
        st.rerun()
    st.info("This page uses your new rate. Saving it also applies it to future readings. Costs already stored do not change.")

data = data.assign(cost=calculate_cost(1, rate) * data["energy_kwh"])
daily = dp.household_daily(data)
units = daily["energy_kwh"].sum()
complete = dp.household_daily(dp.complete_days(data)) if len(dp.complete_days(data)) else daily
cols = st.columns(4)
cols[0].metric("Units used", f"{units:,.2f} kWh", border=True, icon=":material/bolt:")
cols[1].metric("Estimated bill", ui.rupees(calculate_cost(units, rate)), border=True, icon=":material/payments:")
cols[2].metric("Average cost per day", ui.rupees(complete["cost"].mean()),
               help="Uses only days with at least 20 hours of readings.", border=True, icon=":material/calendar_today:")
cols[3].metric("Rate", f"{ui.rupees(rate)} per kWh", border=True, icon=":material/sell:")
st.caption("This is an estimate from simulated readings. It leaves out fixed charges, taxes and slab rates, "
           "which a real electricity bill includes.")

ui.daily_chart(daily, "cost", "Daily cost", "₹")
left, right = st.columns(2)
with left:
    ui.appliance_chart(dp.appliance_totals(data), "cost", "Cost by appliance", "₹")
with right, ui.card("months"):
    st.subheader("Cost by month")
    monthly = daily.groupby(daily["summary_date"].dt.to_period("M")).agg(
        days=("summary_date", "nunique"), energy=("energy_kwh", "sum"), cost=("cost", "sum")).reset_index()
    monthly["summary_date"] = monthly["summary_date"].dt.strftime("%B %Y")
    st.dataframe(monthly.round(2).set_axis(["Month", "Days with readings", "Energy (kWh)", "Cost (₹)"], axis=1),
                 hide_index=True, width="stretch")
