"""Page 6: suggestions calculated by src/recommendations.py."""
import streamlit as st

from src import dashboard_ui as ui

home = ui.household_filter()
ui.header("Energy-Saving Tips", "Based on all complete days of stored readings.")
tips = ui.load("get_recommendations", home["household_id"])
if tips.empty:
    st.info("There are not enough readings for suggestions yet.")
    st.stop()

best = tips.iloc[0]
cols = st.columns(2)
cols[0].metric("Suggestions", len(tips))
cols[1].metric("Largest single saving", f"{ui.rupees(best['monthly_saving_cost'])} per month")
st.caption("Savings are estimates for 30 days. Do not add them together, because some of them overlap.")

for tip in tips.itertuples():
    with st.container(border=True):
        text, saving = st.columns([4, 1], vertical_alignment="center")
        text.markdown(f"**{tip.title}**")
        text.write(tip.reason)
        saving.metric("Saving per month", ui.rupees(tip.monthly_saving_cost), f"{tip.monthly_saving_kwh:.1f} kWh",
                      delta_color="off", delta_arrow="off")
