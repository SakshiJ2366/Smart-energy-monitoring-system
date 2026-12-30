"""Shared parts of the Streamlit pages: data loading, filters and chart style."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import config
from src import database as db

BLUE, ORANGE, GREY, GRID = "#257de0", "#f47230", "#666666", "#e6e6e6"
# One fixed colour per appliance, checked for colour-blind readers in this order.
APPLIANCE_COLOURS = dict(zip(
    ["A001", "A002", "A003", "A004", "A005", "A006", "A007", "A008"],
    ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]))
SEVERITY_ICONS = {"High": "🔴", "Medium": "🟠", "Low": "🟡"}


# ------------------------------------------------------------------ data
@st.cache_data(ttl=30, show_spinner="Loading from PostgreSQL...")
def _query(name, *args):
    with db.connect() as conn:
        return getattr(db, name)(conn, *args)


def load(name, *args, cached=True):
    """Run a function from src/database.py. Shows a message and stops the page on failure."""
    try:
        if cached:
            return _query(name, *args)
        with db.connect() as conn:
            return getattr(db, name)(conn, *args)
    except db.DatabaseError as error:
        st.error(str(error), icon=":material/power_off:")
        st.stop()


def rupees(value):
    return f"₹{value:,.2f}"


def day(value):
    """Format a date as 5 Oct 2026 (works on Windows and Linux)."""
    return f"{value.day} {value:%b %Y}"


# ------------------------------------------------------------------ page parts
def header(title, text, simulated=True):
    """Load the shared style and draw the banner at the top of a page."""
    st.html(config.PROJECT_ROOT / "assets" / "style.css")
    if simulated:
        text += " All readings are simulated. They do not come from a real electricity meter."
    with st.container(key="page_header", gap="xsmall"):
        st.title(title, anchor=False)
        st.caption(text)


def card(name):
    """A white box. The name must be unique on the page; assets/style.css uses it."""
    return st.container(border=True, key=f"card_{name}", height="stretch")


def household_filter():
    """Sidebar choice of household. Returns its row."""
    homes = load("get_households")
    if homes.empty:
        st.info("No household is stored yet. Run: python -m src.setup_database")
        st.stop()
    names = {h.household_id: f"{h.household_name}, {h.flat_number}" for h in homes.itertuples()}
    chosen = st.sidebar.selectbox("Household", list(names), format_func=names.get, key="filter_household")
    return homes.set_index("household_id", drop=False).loc[chosen]


def summary_filters(home, appliances=True):
    """Sidebar date and appliance filters. Returns the filtered daily summary, start and end."""
    data = load("get_daily_summary", home["household_id"])
    if data.empty:
        st.info("No readings are stored yet. Run: python -m src.setup_database")
        st.stop()
    first, last = data["summary_date"].min().date(), data["summary_date"].max().date()
    saved = st.session_state.get("filter_dates")
    if saved is None or any(not first <= d <= last for d in saved):
        st.session_state["filter_dates"] = (first, last)
    dates = st.sidebar.date_input("Date range", min_value=first, max_value=last, key="filter_dates")
    if len(dates) < 2:
        st.info("Choose an end date in the sidebar.")
        st.stop()
    data = data[data["summary_date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))]
    if appliances:
        names = data.drop_duplicates("appliance_id").set_index("appliance_id")["appliance_name"].to_dict()
        chosen = st.sidebar.multiselect("Appliances", list(names), format_func=names.get, key="filter_appliances",
                                        placeholder="All appliances")
        if chosen:
            data = data[data["appliance_id"].isin(chosen)]
    if data.empty:
        st.info("There are no readings for these filters.")
        st.stop()
    return data, dates[0], dates[1]


# ------------------------------------------------------------------ charts
def show(fig, title, y_title=None, height=340, grid=True):
    """Draw a chart in a card, in the shared style."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", paper_bgcolor="white",
                      bargap=0.35, barcornerradius=4, hoverlabel=dict(bgcolor="white"), font=dict(color="#191919"),
                      legend=dict(orientation="h", y=-0.2, title=None))
    fig.update_xaxes(showgrid=False, tickfont_color=GREY)
    fig.update_yaxes(showgrid=grid, gridcolor=GRID, zeroline=False, tickfont_color=GREY, title=y_title, title_font_color=GREY)
    with card("chart_" + title.lower().replace(" ", "_")):
        st.subheader(title, anchor=False)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=title)


def daily_chart(daily, column, title, unit, colour=BLUE):
    hover = "%{x|%a %d %b %Y}<br>" + ("₹%{y:,.2f}" if unit == "₹" else "%{y:.2f} " + unit) + "<extra></extra>"
    show(go.Figure(go.Bar(x=daily["summary_date"], y=daily[column], marker_color=colour, hovertemplate=hover)),
         title, "Cost (₹)" if unit == "₹" else f"Energy ({unit})")


def appliance_chart(totals, column, title, unit, colour=BLUE):
    """Horizontal bars, largest at the top."""
    totals = totals.sort_values(column)
    text = [rupees(v) if unit == "₹" else f"{v:,.1f} {unit}" for v in totals[column]]
    fig = go.Figure(go.Bar(x=totals[column], y=totals["appliance_name"], orientation="h", marker_color=colour,
                           text=text, textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{text}<extra></extra>"))
    # Room on the right for the labels.
    fig.update_xaxes(showticklabels=False, range=[0, max(totals[column].max() * 1.25, 0.01)])
    show(fig, title, grid=False)
