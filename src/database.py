"""PostgreSQL connection and every SQL query the Python code uses."""
import re
from contextlib import contextmanager

import pandas as pd
import psycopg
from psycopg.rows import dict_row

from src import config


class DatabaseError(Exception):
    """A database problem, described in words a user can act on."""


@contextmanager
def connect(dbname=None, autocommit=False):
    """Open a connection. Commits on success, rolls back on error, always closes."""
    try:
        conn = psycopg.connect(
            host=config.get("DB_HOST", "localhost"), port=config.get("DB_PORT", "5432"),
            dbname=dbname or config.get("DB_NAME"), user=config.get("DB_USER"),
            password=config.get("DB_PASSWORD"), connect_timeout=5,
            options=f"-c timezone={config.TIMEZONE}", autocommit=autocommit)
    except psycopg.OperationalError as error:
        raise DatabaseError(
            "Could not connect to PostgreSQL. Check that the server is running, that .env has the right "
            f"settings, and that you have run: python -m src.setup_database\nDetails: {error}") from error
    except RuntimeError as error:      # a setting is missing from .env
        raise DatabaseError(str(error)) from error
    try:
        with conn:
            yield conn
    except psycopg.errors.UndefinedTable as error:
        raise DatabaseError("The tables do not exist yet. Run: python -m src.setup_database") from error
    except psycopg.Error as error:
        raise DatabaseError(f"The database could not complete the request: {error}") from error


def fetch_df(conn, sql, params=None):
    """Run a SELECT and return a DataFrame. Values go in params, never into the SQL text."""
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


# ------------------------------------------------------------------ setup and import
def run_sql_file(conn, filename):
    conn.execute((config.SQL_DIR / filename).read_text(encoding="utf-8"))


def import_historical_csv(conn, csv_path=config.CSV_PATH):
    """Run 04_import_historical_data.sql and return (rows added, rows skipped).

    The \\copy line only works in psql, so Python sends the CSV itself at that point.
    conn must use autocommit, because the SQL file has its own BEGIN and COMMIT.
    """
    script = (config.SQL_DIR / "04_import_historical_data.sql").read_text(encoding="utf-8")
    lines = script.splitlines()
    split = next(i for i, line in enumerate(lines) if line.startswith("\\copy"))
    count = "SELECT count(*) FROM energy_readings WHERE source = 'simulated_csv'"
    before = conn.execute(count).fetchone()[0]
    try:
        conn.execute("\n".join(lines[:split]))
        with conn.cursor() as cur, cur.copy("COPY staging FROM STDIN WITH (FORMAT csv, HEADER true)") as copy:
            with open(csv_path, "rb") as file:
                while block := file.read(1 << 20):
                    copy.write(block)
        rows = conn.execute("SELECT count(*) FROM staging").fetchone()[0]
        # Sending these statements one at a time is much faster than sending them as one block.
        remaining = re.sub(r"--.*", "", "\n".join(lines[split + 1:]))
        for statement in remaining.split(";"):
            if statement.strip():
                conn.execute(statement)
    except Exception:
        conn.execute("ROLLBACK")
        raise
    added = conn.execute(count).fetchone()[0] - before
    return added, rows - added


# ------------------------------------------------------------------ reading data
def get_households(conn):
    return fetch_df(conn, "SELECT household_id, household_name, flat_number, "
                          "electricity_rate::float8 AS electricity_rate FROM households ORDER BY household_id")


def get_appliances(conn, household_id=None):
    """Return {appliance_id: details}, for one household or for all."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""
            SELECT a.appliance_id, a.household_id, a.appliance_name, a.power_factor_on::float8, a.power_factor_off::float8,
                   a.max_power_w::float8, a.max_continuous_hours::float8, h.electricity_rate::float8
            FROM appliances a JOIN households h USING (household_id)
            WHERE %(home)s::text IS NULL OR a.household_id = %(home)s
            ORDER BY a.appliance_id""", {"home": household_id})
        return {row["appliance_id"]: row for row in cur.fetchall()}


def get_daily_summary(conn, household_id):
    df = fetch_df(conn, """
        SELECT s.summary_date, s.appliance_id, a.appliance_name, s.total_energy_kwh::float8 AS energy_kwh,
               s.total_cost::float8 AS cost, s.usage_hours::float8, s.monitored_hours::float8, s.max_power_w::float8
        FROM daily_energy_summary s JOIN appliances a USING (appliance_id)
        WHERE s.household_id = %s ORDER BY s.summary_date, s.appliance_id""", [household_id])
    df["summary_date"] = pd.to_datetime(df["summary_date"])
    return df


def get_hourly_energy(conn, household_id, start, end, appliance_ids):
    """Total energy in each hour of the day (0 to 23) between two dates."""
    return fetch_df(conn, """
        SELECT EXTRACT(HOUR FROM reading_time)::int AS hour, SUM(energy_kwh)::float8 AS energy_kwh
        FROM energy_readings
        WHERE household_id = %s AND reading_time >= %s::date AND reading_time < %s::date + 1
          AND appliance_id = ANY(%s)
        GROUP BY hour ORDER BY hour""", [household_id, start, end, list(appliance_ids)])


def _readings(conn, where, params, tail=""):
    df = fetch_df(conn, f"""
        SELECT r.reading_time, r.appliance_id, a.appliance_name, r.voltage::float8, r.current_a::float8,
               r.power_w::float8, r.energy_kwh::float8, r.interval_seconds, r.status, r.source
        FROM energy_readings r JOIN appliances a USING (appliance_id)
        WHERE {where} {tail}""", params)
    if not df.empty:
        df["reading_time"] = pd.to_datetime(df["reading_time"], utc=True).dt.tz_convert(config.TIMEZONE)
    return df


def get_readings(conn, household_id):
    """All readings of a household, oldest first."""
    return _readings(conn, "r.household_id = %s", [household_id], "ORDER BY r.reading_time, r.appliance_id")


def get_latest_readings(conn, household_id):
    """The newest reading of each appliance (one quick index lookup per appliance)."""
    return _readings(conn, """r.reading_id IN (
        SELECT (SELECT x.reading_id FROM energy_readings x WHERE x.appliance_id = p.appliance_id
                ORDER BY x.reading_time DESC LIMIT 1)
        FROM appliances p WHERE p.household_id = %s)""", [household_id], "ORDER BY r.appliance_id")


def get_recent_readings(conn, household_id, appliance_id, hours):
    """One appliance's readings for the last few hours before its newest reading."""
    return _readings(conn, """r.household_id = %(home)s AND r.appliance_id = %(app)s AND r.reading_time >
        (SELECT max(reading_time) FROM energy_readings WHERE appliance_id = %(app)s) - make_interval(hours => %(hours)s)""",
        {"home": household_id, "app": appliance_id, "hours": hours}, "ORDER BY r.reading_time")


def get_source_counts(conn, household_id):
    return fetch_df(conn, "SELECT source, count(*) AS readings FROM energy_readings WHERE household_id = %s "
                          "GROUP BY source ORDER BY source", [household_id])


def get_alerts(conn, household_id):
    df = fetch_df(conn, """
        SELECT x.alert_date, x.severity, x.appliance_id, COALESCE(a.appliance_name, 'Whole home') AS appliance_name,
               x.alert_type, x.reason, x.recommended_action
        FROM alerts x LEFT JOIN appliances a USING (appliance_id)
        WHERE x.household_id = %s ORDER BY x.alert_date DESC, x.alert_id""", [household_id])
    df["alert_date"] = pd.to_datetime(df["alert_date"])
    return df


def get_recommendations(conn, household_id):
    return fetch_df(conn, """
        SELECT COALESCE(a.appliance_name, 'Whole home') AS appliance_name, r.title, r.reason,
               r.monthly_saving_kwh::float8, r.monthly_saving_cost::float8
        FROM energy_recommendations r LEFT JOIN appliances a USING (appliance_id)
        WHERE r.household_id = %s ORDER BY r.monthly_saving_kwh DESC""", [household_id])


# ------------------------------------------------------------------ writing data
def insert_reading(conn, reading, rate, cost, source):
    """Store one validated reading. Returns False if it was already stored."""
    cur = conn.execute("""
        INSERT INTO energy_readings (household_id, appliance_id, reading_time, interval_seconds, voltage, current_a,
                                     power_w, energy_kwh, electricity_rate, estimated_cost, status, source)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (appliance_id, reading_time) DO NOTHING""",
        [reading["household_id"], reading["appliance_id"], reading["reading_time"], int(reading["interval_seconds"]),
         reading["voltage"], reading["current"], reading["power"], reading["energy_kwh"], rate, cost,
         reading["status"], source])
    return cur.rowcount == 1


def refresh_daily_summary(conn, start, end):
    conn.execute("SELECT refresh_daily_summary(%s::date, %s::date)", [start, end])


def set_electricity_rate(conn, household_id, rate):
    """Change the rate for future readings. Costs already stored stay as they are."""
    conn.execute("UPDATE households SET electricity_rate = %s WHERE household_id = %s", [rate, household_id])


def save_alerts(conn, household_id, alerts):
    """Make the alerts table match the given list: add, update, and remove outdated rows."""
    ids = [0]
    for a in alerts:
        ids.append(conn.execute("""
            INSERT INTO alerts (household_id, appliance_id, alert_date, alert_type, severity, reason, recommended_action)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT ON CONSTRAINT uq_alert DO UPDATE SET severity = EXCLUDED.severity,
                reason = EXCLUDED.reason, recommended_action = EXCLUDED.recommended_action
            RETURNING alert_id""", [household_id, a["appliance_id"], a["alert_date"], a["alert_type"], a["severity"],
                                    a["reason"], a["recommended_action"]]).fetchone()[0])
    conn.execute("DELETE FROM alerts WHERE household_id = %s AND NOT alert_id = ANY(%s)", [household_id, ids])


def save_recommendations(conn, household_id, items):
    """Replace the household's recommendations with a new list."""
    conn.execute("DELETE FROM energy_recommendations WHERE household_id = %s", [household_id])
    for r in items:
        conn.execute("""
            INSERT INTO energy_recommendations (household_id, appliance_id, title, reason, monthly_saving_kwh, monthly_saving_cost)
            VALUES (%s, %s, %s, %s, %s, %s)""",
            [household_id, r["appliance_id"], r["title"], r["reason"], r["saving_kwh"], r["saving_cost"]])
