import streamlit as st

st.set_page_config(
    page_title="Smart Energy Monitoring System",
    layout="wide"
)

st.title("⚡ Smart Energy Monitoring and Management System")
st.subheader("Electricity Consumption Dashboard")

st.write("Enter your electrical details below.")

# Input values
voltage = st.number_input(
    "Voltage (V)",
    min_value=0.0,
    value=230.0
)

current = st.number_input(
    "Current (A)",
    min_value=0.0,
    value=2.0
)

hours = st.number_input(
    "Daily Usage (Hours)",
    min_value=0.0,
    value=5.0
)

days = st.number_input(
    "Number of Days",
    min_value=1,
    value=30
)

rate = st.number_input(
    "Electricity Rate (₹ per unit)",
    min_value=0.0,
    value=8.0
)

# Calculations
power = voltage * current

daily_energy = (power * hours) / 1000

total_energy = daily_energy * days

bill = total_energy * rate

# Dashboard
st.header("📊 Energy Monitoring Results")

col1, col2 = st.columns(2)

with col1:
    st.metric("Voltage", f"{voltage:.2f} V")
    st.metric("Power", f"{power:.2f} W")
    st.metric("Daily Energy", f"{daily_energy:.2f} kWh")

with col2:
    st.metric("Current", f"{current:.2f} A")
    st.metric("Total Energy Consumption", f"{total_energy:.2f} kWh")
    st.metric("Estimated Electricity Bill", f"₹ {bill:.2f}")

st.success("Electricity bill calculated successfully!")