"""Page 9: what the project does, what it taught, and interview questions."""
import streamlit as st

from src import dashboard_ui as ui
from src import data_processing as dp

STEPS = [
    (":material/memory:", "1. Collect", "A 30-day CSV file, or an ESP32 simulated in Wokwi that sends readings by MQTT."),
    (":material/fact_check:", "2. Check", "Python checks every reading and rejects wrong values."),
    (":material/database:", "3. Store", "PostgreSQL saves the readings and blocks duplicates."),
    (":material/analytics:", "4. Analyse", "Pandas finds totals, unusual use and ways to save."),
    (":material/dashboard:", "5. Show", "Streamlit and Plotly show the results as pages and charts."),
]
SKILLS = {
    "Python and Pandas": "Cleaning, grouping and analysing readings",
    "PostgreSQL and SQL": "Tables, constraints, indexes and safe queries",
    "Streamlit and Plotly": "Dashboard pages, filters and charts",
    "MQTT and ESP32": "Sending device readings to Python",
    "Pytest": "Testing formulas, data checks, the database and pages",
}
QUESTIONS = {
    "Explain your project in one minute.":
        "It stores the electricity readings of each appliance in PostgreSQL and shows them on a Streamlit dashboard. "
        "A user can see total use, the estimated bill, unusual use and ways to save. "
        "The readings are simulated, from a CSV file or an ESP32 in Wokwi.",
    "How do you calculate the bill?":
        "**Power (W)** = voltage × current × power factor  \n**Energy (kWh)** = power × hours ÷ 1000  \n"
        "**Cost (₹)** = energy × rate per unit  \n\n"
        "Example: 230 V × 2 A = 460 W. For 5 hours a day over 30 days that is 69 kWh. At ₹8 per unit it costs ₹552.",
    "What is the power factor?":
        "The share of the current that does useful work, from 0 to 1. A heater is close to 1. Motors and air conditioners are lower.",
    "Why did you use PostgreSQL and not only the CSV file?":
        "The database blocks duplicate readings, checks values with constraints, finds data quickly with indexes, "
        "and can receive new live readings while the dashboard is open.",
    "What is MQTT and why did you use it?":
        "A lightweight way for devices to send messages. The ESP32 publishes to a topic on a broker, and the Python receiver "
        "subscribes to that topic. It suits small devices because the messages are small.",
    "How do the alerts work?":
        "They use fixed rules. For example, there is an alert when the home uses more than 1.5 times a typical (median) day, "
        "or when an appliance runs longer than its limit. The median is used because a few very high days do not change it much.",
    "How do you handle wrong data?":
        "Each reading is checked before it is saved: missing values, negative numbers, unknown appliances, future times, and whether "
        "power matches voltage × current × power factor. Wrong readings are rejected and the reason is logged.",
    "How do you prevent SQL injection?":
        "Values are passed to the query as parameters. They are never joined into the SQL text.",
    "How did you test the project?":
        "With Pytest. The tests cover formulas, data checks, alerts, the database and every dashboard page. "
        "Database tests use a separate test database, so project data is safe.",
    "Is the data real? What would you improve?":
        "No, it is simulated. Next steps are a real ESP32 with isolated sensors, a private MQTT broker, a login, "
        "and taxes and slab rates in the bill.",
}

home = ui.household_filter()
ui.header("Project Learning", "The goal, how it works, what was achieved, and interview questions.")

summary = ui.load("get_daily_summary", home["household_id"])
if summary.empty:
    st.info("No readings are stored yet. Run: python -m src.setup_database")
    st.stop()
tips = ui.load("get_recommendations", home["household_id"])
totals = dp.appliance_totals(summary)

left, right = st.columns(2)
with left, ui.card("goal"):
    st.subheader(":material/flag: Goal", anchor=False)
    st.write("Help a home see how much electricity each appliance uses, what it costs, and where it can save.")
with right, ui.card("problem"):
    st.subheader(":material/help: Problem", anchor=False)
    st.write("A monthly bill shows only the total. It does not show which appliance used the most, or when something went wrong.")

st.subheader("How it works", anchor=False)
for i, (col, (icon, name, text)) in enumerate(zip(st.columns(len(STEPS)), STEPS)):
    with col, ui.card(f"step_{i}"):
        st.markdown(f"{icon} **{name}**")
        st.write(text)

st.subheader("What was achieved", anchor=False)
cols = st.columns(4)
cols[0].metric("Readings stored", f"{ui.load('get_source_counts', home['household_id'])['readings'].sum():,}",
               border=True, icon=":material/database:")
cols[1].metric("Appliances compared", len(totals), border=True, icon=":material/electrical_services:")
cols[2].metric("Alerts found", len(ui.load("get_alerts", home["household_id"])), border=True, icon=":material/notifications:")
cols[3].metric("Saving tips", len(tips), border=True, icon=":material/lightbulb:")

if totals["energy_kwh"].sum():
    share = totals["energy_kwh"].iloc[0] / totals["energy_kwh"].sum()
    finding = f"**Key finding:** {totals['appliance_name'].iloc[0]} used {share:.0%} of the electricity."
    if not tips.empty:
        finding += (f" The biggest saving found is \"{tips['title'].iloc[0]}\", "
                    f"about {ui.rupees(tips['monthly_saving_cost'].iloc[0])} a month.")
    st.success(finding, icon=":material/insights:")

left, right = st.columns(2)
with left, ui.card("skills"):
    st.subheader(":material/school: Skills learned", anchor=False)
    st.markdown("\n".join(f"- **{name}:** {text}" for name, text in SKILLS.items()))
with right, ui.card("limits"):
    st.subheader(":material/rocket_launch: Limits and next steps", anchor=False)
    st.markdown("""
- **Simulated data:** next, use a real ESP32 with isolated sensors
- **Simple bill:** next, add fixed charges, taxes and slab rates
- **Public MQTT broker:** next, use a private one with a password
- **No login:** next, add user accounts
""")

st.subheader("Interview questions", anchor=False)
st.caption("Try to answer first, then click the question to check.")
for number, (question, answer) in enumerate(QUESTIONS.items(), 1):
    with st.expander(f"{number}. {question}"):
        st.markdown(answer)
