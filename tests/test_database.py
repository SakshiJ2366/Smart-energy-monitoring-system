import psycopg
import pytest

from src import config
from src import database as db

pytestmark = pytest.mark.database


def store(conn, reading):
    return db.insert_reading(conn, reading, 8, 0.024278, "wokwi")


def test_all_tables_exist(conn):
    tables = {r[0] for r in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")}
    assert {"households", "appliances", "energy_readings", "daily_energy_summary", "alerts",
            "energy_recommendations"} <= tables


def test_csv_import_is_complete(conn):
    count, energy, cost = conn.execute("SELECT count(*), sum(energy_kwh), sum(estimated_cost) FROM energy_readings").fetchone()
    assert count == 69120
    assert float(energy) == pytest.approx(315.85, abs=0.005)
    assert float(cost) == pytest.approx(float(energy) * 8, abs=0.01)


def test_times_are_stored_as_indian_time(conn):
    first = conn.execute("SELECT min(reading_time) FROM energy_readings").fetchone()[0]
    assert first.isoformat() == "2026-10-01T00:00:00+05:30"


def test_importing_again_adds_nothing(test_database):
    with db.connect(test_database, autocommit=True) as conn:
        assert db.import_historical_csv(conn) == (0, 69120)


def test_summary_matches_readings(conn):
    summary = db.get_daily_summary(conn, "H001")
    assert len(summary) == 30 * 8
    assert summary["energy_kwh"].sum() == pytest.approx(315.85, abs=0.005)
    ac_first_day = summary.query("appliance_id == 'A002'").iloc[0]
    assert ac_first_day["usage_hours"] == 5.17        # the same as daily_usage_hours in the CSV


def test_duplicate_reading_is_stored_once(conn, reading):
    assert store(conn, reading) is True
    assert store(conn, reading) is False


@pytest.mark.parametrize("field, value", [("appliance_id", "A999"), ("household_id", "H999"), ("voltage", -1), ("status", "??")])
def test_database_refuses_bad_rows(conn, reading, field, value):
    with pytest.raises(psycopg.IntegrityError):
        store(conn, reading | {field: value})


def test_known_unusual_days_raise_alerts(conn):
    alerts = db.get_alerts(conn, "H001")
    found = set(zip(alerts["alert_date"].dt.day, alerts["appliance_name"]))
    assert {(8, "Air Conditioner"), (19, "Water Heater"), (27, "Refrigerator")} <= found
    assert set(alerts.query("alert_type == 'high_daily_consumption'")["alert_date"].dt.day) == {8, 13, 14, 15, 24, 25}
    # Normal compressor cycles must not raise alerts: only the fault on 27 October does.
    assert set(alerts.query("appliance_name == 'Refrigerator'")["alert_date"].dt.day) == {27}


def test_connection_failure_has_a_helpful_message(monkeypatch):
    monkeypatch.setenv("DB_PORT", "1")
    with pytest.raises(db.DatabaseError, match="Could not connect to PostgreSQL"):
        with db.connect():
            pass


def test_missing_setting_has_a_helpful_message(monkeypatch):
    monkeypatch.delenv("DB_USER")
    with pytest.raises(db.DatabaseError, match="env.example"):
        with db.connect():
            pass
