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
cols[0].metric("Suggestions", len(tips), border=True, icon=":material/lightbulb:")
cols[1].metric("Largest single saving", f"{ui.rupees(best['monthly_saving_cost'])} per month", border=True, icon=":material/savings:")
st.caption("Savings are estimates for 30 days. Do not add them together, because some of them overlap.")

for i, tip in enumerate(tips.itertuples()):
    if i % 2 == 0:
        row = st.columns(2)
    with row[i % 2], ui.card(f"tip_{tip.Index}"):
        text, saving = st.columns([3, 1], vertical_alignment="center")
        text.markdown(f"**{tip.title}**")
        text.write(tip.reason)
        saving.metric("Saving per month", ui.rupees(tip.monthly_saving_cost), f"{tip.monthly_saving_kwh:.1f} kWh",
                      delta_color="off", delta_arrow="off")
