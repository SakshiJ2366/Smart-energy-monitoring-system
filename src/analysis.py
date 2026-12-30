"""Recalculates alerts and recommendations from the stored readings."""
from src import database as db
from src.alerts import detect_alerts
from src.recommendations import generate_recommendations


def refresh_analysis(conn, household_id):
    """Update both tables and return (number of alerts, number of recommendations)."""
    appliances = db.get_appliances(conn, household_id)
    summary = db.get_daily_summary(conn, household_id)
    readings = db.get_readings(conn, household_id)
    if readings.empty:
        return 0, 0
    alerts = detect_alerts(summary, readings, appliances)
    rate = next(iter(appliances.values()))["electricity_rate"]
    tips = generate_recommendations(summary, readings, alerts, appliances, rate)
    db.save_alerts(conn, household_id, alerts)
    db.save_recommendations(conn, household_id, tips)
    return len(alerts), len(tips)
