# Smart Energy Monitoring and Management System

This project shows how much electricity each appliance in a home uses, what it costs, when something looks wrong, and how to save energy.

It uses a 30-day dataset for one household (Sakshi Home, Flat D-1102) and can receive new readings from an ESP32 simulated in Wokwi.

> **All readings are simulated.** Neither the dataset nor the Wokwi readings come from a real electricity meter.

## Features

- Dashboard with total energy, estimated bill, appliance comparison and hourly patterns
- Live page that receives simulated ESP32 readings, and says clearly when nothing is live
- Alerts for high use, long running times and use at unusual hours
- Energy-saving tips calculated from the stored readings
- PostgreSQL storage, with checks before anything is saved
- Automated tests

## Technologies

| Technology | Used for |
|---|---|
| ESP32 and C++ | Creating and sending simulated readings |
| Wokwi | Simulating the ESP32 in a browser |
| MQTT | Carrying readings from Wokwi to Python |
| Python and Pandas | Checking and analysing readings |
| PostgreSQL and psycopg | Storing readings |
| Streamlit and Plotly | Dashboard and charts |

## Architecture

```mermaid
flowchart LR
    CSV[30-day CSV] -->|src/setup_database.py| DB[(PostgreSQL)]
    ESP[ESP32 in Wokwi] -->|MQTT over WiFi| BROKER[Public MQTT broker]
    BROKER --> MON[src/monitoring.py<br>checks each reading]
    MON --> DB
    DB --> AN[Alerts and tips]
    AN --> DB
    DB --> UI[Streamlit dashboard]
```

## Folder structure

```
├── main.py             Starts the dashboard
├── pages/              Dashboard pages
├── src/                Python modules: database, validation, alerts, tips, MQTT receiver
├── database/           SQL files 01 to 05
├── data/               The original CSV dataset
├── esp32/wokwi/        Circuit and ESP32 program
├── tests/              Automated tests
├── docs/               Guides
├── reports/            Dataset reports and charts
└── legacy/             The first version of the project, unchanged
```

## Setup

You need Python 3.12 or newer and PostgreSQL 15 or newer. Run every command from the project's main folder. If you get stuck, see the [installation guide](docs/INSTALLATION_GUIDE.md).

**1. Create a Python environment and install the packages**

Windows PowerShell:

```powershell
py -m venv .venv-win
.venv-win\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

A Windows environment does not work in WSL, or the other way round, so they have different names here.

**2. Create your settings file**

Copy `.env.example` to `.env` and choose a `DB_PASSWORD`. If your PostgreSQL admin login needs a password, also fill in `DB_ADMIN_PASSWORD`. Never commit `.env`.

**3. Create the database and import the CSV**

```
python -m src.setup_database
```

It should finish with `69,120 readings added`. You can run it again safely: stored readings are skipped.

**4. Start the dashboard**

```
streamlit run main.py
```

Open http://localhost:8501.

## Live readings from Wokwi

1. Start the receiver in a second terminal: `python -m src.monitoring`
2. Run the ESP32 simulation as described in the [ESP32 and Wokwi guide](docs/ESP32_WOKWI_GUIDE.md).
3. Open **Live Monitoring** and turn on **Refresh every 5 seconds**.

## Tests

```
python -m pytest
```

Database tests use the separate `smart_energy_test_db`. They are skipped if PostgreSQL is not available.

## Known limits

- Bills are estimates. Fixed charges, taxes and slab rates are not included.
- Wokwi has no mains voltage or current sensor, so two knobs stand in for them.
- The MQTT broker is public and has no password. Use it only for simulated data.
- The dashboard has no login. Run it only on your own computer.

## More documentation

[Overview](docs/PROJECT_OVERVIEW.md) · [How everything works](docs/PROJECT_DOCUMENTATION.md) · [Architecture](docs/SYSTEM_ARCHITECTURE.md) · [Database](docs/DATABASE_DOCUMENTATION.md) · [Dataset](docs/DATASET_DOCUMENTATION.md) · [ESP32 and Wokwi](docs/ESP32_WOKWI_GUIDE.md) · [Installation](docs/INSTALLATION_GUIDE.md) · [Workflow](docs/PROJECT_WORKFLOW.md)
