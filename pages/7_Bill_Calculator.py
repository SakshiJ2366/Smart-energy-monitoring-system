"""Page 7: the project's original bill calculator (see legacy/main.py)."""
import streamlit as st

from src import dashboard_ui as ui
from src.energy_calculation import calculate_cost, calculate_energy, calculate_power

ui.header("Bill Calculator", "Estimate the cost of any appliance. This page uses only the values you type, not the stored readings.",
          simulated=False)

with ui.card("inputs"):
    left, right = st.columns(2)
voltage = left.number_input("Voltage (V)", min_value=0.0, value=230.0)
current = right.number_input("Current (A)", min_value=0.0, value=2.0)
hours = left.number_input("Daily usage (hours)", min_value=0.0, max_value=24.0, value=5.0)
days = right.number_input("Number of days", min_value=1, value=30)
rate = left.number_input("Electricity rate (₹ per kWh)", min_value=0.0, value=8.0)
factor = right.number_input("Power factor", min_value=0.1, max_value=1.0, value=1.0, step=0.05,
                            help="Use 1 for heaters. Motors and air conditioners are often between 0.8 and 0.95.")

power = calculate_power(voltage, current, factor)
daily = calculate_energy(power, hours * 3600)
cols = st.columns(4)
cols[0].metric("Power", f"{power:,.2f} W", border=True, icon=":material/speed:")
cols[1].metric("Energy per day", f"{daily:,.2f} kWh", border=True, icon=":material/calendar_today:")
cols[2].metric("Total energy", f"{daily * days:,.2f} kWh", border=True, icon=":material/bolt:")
cols[3].metric("Estimated bill", f"₹{calculate_cost(daily * days, rate):,.2f}", border=True, icon=":material/payments:")
