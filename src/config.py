"""Project settings, read from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_ROOT / "data" / "household_energy_data.csv"
SQL_DIR = PROJECT_ROOT / "database"
LOG_DIR = PROJECT_ROOT / "logs"
TIMEZONE = "Asia/Kolkata"

# Values already set in the environment win over the .env file.
load_dotenv(PROJECT_ROOT / ".env")


def get(name, default=None):
    """Return a setting, or raise a clear error if a required one is missing."""
    value = os.getenv(name, default)
    if value is None:
        raise RuntimeError(f"Setting {name} is missing. Copy .env.example to .env and fill it in.")
    return value
