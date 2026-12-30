"""Page 8: the estimated bill, laid out like a printed bill."""
import pandas as pd
import streamlit as st

from src import config
from src import dashboard_ui as ui
from src import data_processing as dp
from src.bill_receipt import as_document, build_receipt
from src.energy_calculation import calculate_cost

home = ui.household_filter()
data, start, end = ui.summary_filters(home)
ui.header("Bill Receipt", f"Bill for {ui.day(start)} to {ui.day(end)}.")

rate = float(home["electricity_rate"])
data = data.assign(cost=calculate_cost(1, rate) * data["energy_kwh"])
receipt = build_receipt(home, dp.appliance_totals(data), dp.household_daily(data), ui.day(start), ui.day(end), rate,
                        ui.day(pd.Timestamp.now(tz=config.TIMEZONE)))

text, button = st.columns([3, 1], vertical_alignment="center")
text.write("Choose the dates and appliances in the sidebar. To save as PDF, download the bill, open it and press Ctrl+P.")
button.download_button("Download bill", as_document(receipt), f"electricity_bill_{start}_to_{end}.html", "text/html",
                       type="primary", icon=":material/download:", on_click="ignore", width="stretch")
st.html(receipt)
st.caption("The bill uses the household's saved rate. You can change it on the Electricity Bill page.")
