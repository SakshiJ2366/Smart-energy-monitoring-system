"""Shared test data. Database tests use only the test database, never the project data."""
import os
from datetime import datetime, timezone

import pytest

from src import config
from src import database as db

TEST_DB = config.get("DB_TEST_NAME", "smart_energy_test_db")


@pytest.fixture
def appliances():
    common = {"household_id": "H001", "electricity_rate": 8.0}
    return {
        "A002": {**common, "appliance_id": "A002", "appliance_name": "Air Conditioner", "power_factor_on": 0.95,
                 "power_factor_off": 0.5, "max_power_w": 1700.0, "max_continuous_hours": 8.5},
        "A005": {**common, "appliance_id": "A005", "appliance_name": "Refrigerator", "power_factor_on": 0.8,
                 "power_factor_off": 0.6, "max_power_w": 260.0, "max_continuous_hours": 2.0},
    }


@pytest.fixture
def reading():
    """A correct reading: 230 V x 5 A x 0.95 = 1092.5 W for 10 seconds."""
    return {"household_id": "H001", "appliance_id": "A002", "interval_seconds": 10, "voltage": 230.0, "current": 5.0,
            "power": 1092.5, "energy_kwh": 0.0030347, "status": "ON",
            "reading_time": datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)}


@pytest.fixture(scope="session")
def test_database():
    """Prepare the test database once. The CSV stays imported between runs."""
    if not TEST_DB.endswith("_test_db"):
        pytest.exit("DB_TEST_NAME must end in _test_db, so that tests can never touch project data.")
    from src.setup_database import build_database
    try:
        with db.connect(TEST_DB):
            pass
    except db.DatabaseError as error:
        pytest.skip(f"PostgreSQL test database is not available: {error}")
    build_database(TEST_DB)      # a problem here is a real failure, so it is not skipped
    # Everything started by the tests, including the pages, now uses the test database.
    os.environ["DB_NAME"] = TEST_DB
    return TEST_DB


@pytest.fixture
def conn(test_database):
    """A connection whose changes are always undone after the test."""
    with db.connect(test_database) as connection:
        assert connection.info.dbname == TEST_DB
        yield connection
        connection.rollback()
