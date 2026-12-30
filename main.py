"""Starts the dashboard.  Run:  streamlit run main.py"""
import streamlit as st

st.set_page_config(page_title="Smart Energy Monitoring System", page_icon="⚡", layout="wide")

# Streamlit forgets filter choices when the page changes, unless they are set again.
for key in list(st.session_state):
    if key.startswith("filter_"):
        st.session_state[key] = st.session_state[key]

st.navigation([
    st.Page("pages/1_Home_Overview.py", title="Home Overview", icon=":material/home:", default=True),
    st.Page("pages/2_Live_Monitoring.py", title="Live Monitoring", icon=":material/sensors:"),
    st.Page("pages/3_Appliance_Analysis.py", title="Appliance Analysis", icon=":material/bar_chart:"),
    st.Page("pages/4_Electricity_Bill.py", title="Electricity Bill", icon=":material/receipt_long:"),
    st.Page("pages/5_Alerts.py", title="Alerts", icon=":material/notifications:"),
    st.Page("pages/6_Energy_Saving_Tips.py", title="Energy-Saving Tips", icon=":material/lightbulb:"),
    st.Page("pages/7_Bill_Calculator.py", title="Bill Calculator", icon=":material/calculate:"),
]).run()
