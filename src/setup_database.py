"""One-time setup: creates the databases and tables, then imports the CSV.

Run from the project's main folder:  python -m src.setup_database
It is safe to run again: existing readings are skipped, not duplicated.
"""
import argparse
import sys

import pandas as pd
import psycopg
from psycopg import sql

from src import config
from src import database as db
from src.analysis import refresh_analysis
from src.data_validation import validate_csv


def create_role_and_databases():
    """Python version of 01_create_database.sql. Never changes an existing role or database."""
    user = config.get("DB_USER")
    with psycopg.connect(host=config.get("DB_HOST", "localhost"), port=config.get("DB_PORT", "5432"),
                         dbname="postgres", user=config.get("DB_ADMIN_USER", "postgres"),
                         password=config.get("DB_ADMIN_PASSWORD", "") or None,
                         connect_timeout=5, autocommit=True) as admin:
        if admin.info.server_version < 150000:
            sys.exit("This project needs PostgreSQL 15 or newer.")
        if not admin.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [user]).fetchone():
            admin.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(user), sql.Literal(config.get("DB_PASSWORD"))))
            print(f"Created login {user}")
        for name in (config.get("DB_NAME"), config.get("DB_TEST_NAME", "smart_energy_test_db")):
            if not admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name]).fetchone():
                admin.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(name), sql.Identifier(user)))
                print(f"Created database {name}")


def build_database(dbname=None):
    """Create the tables, import the CSV and calculate the analysis. Returns (added, skipped)."""
    problems = validate_csv(pd.read_csv(config.CSV_PATH))
    if problems:
        raise ValueError("The CSV was not imported:\n  " + "\n  ".join(problems))
    with db.connect(dbname, autocommit=True) as conn:
        conn.execute("SET client_min_messages = warning")
        db.run_sql_file(conn, "02_create_tables.sql")
        with conn.transaction():
            db.run_sql_file(conn, "03_constraints_indexes.sql")
        result = db.import_historical_csv(conn)
        for household_id in db.get_households(conn)["household_id"]:
            with conn.transaction():
                refresh_analysis(conn, household_id)
    return result


def main():
    parser = argparse.ArgumentParser(description="Set up the PostgreSQL database.")
    parser.add_argument("--skip-create", action="store_true",
                        help="the login and databases already exist, so no admin login is needed")
    args = parser.parse_args()
    try:
        if not args.skip_create:
            create_role_and_databases()
        added, skipped = build_database()
    except psycopg.OperationalError as error:
        sys.exit(f"Admin login failed. Check that PostgreSQL is running and check DB_ADMIN_USER and "
                 f"DB_ADMIN_PASSWORD in .env.\nDetails: {error}")
    except (db.DatabaseError, RuntimeError, ValueError, OSError) as error:
        sys.exit(str(error))
    print(f"CSV import finished: {added:,} readings added, {skipped:,} already stored.")


if __name__ == "__main__":
    main()
