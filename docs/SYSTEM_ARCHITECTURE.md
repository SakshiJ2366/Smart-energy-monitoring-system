# System architecture

## How a reading travels

```mermaid
sequenceDiagram
    participant E as ESP32 (Wokwi)
    participant B as MQTT broker
    participant M as src/monitoring.py
    participant D as PostgreSQL
    participant S as Streamlit
    E->>B: One message per appliance, every 10 seconds
    B->>M: Passes the message on
    M->>M: Checks the values
    alt Reading is valid
        M->>D: Stores it with its cost
    else Reading is not valid
        M->>M: Logs the reason
    end
    M->>D: Updates summaries, alerts and tips every minute
    S->>D: Asks for data
    D->>S: Returns rows for the page
```

## Example message

```json
{
  "household_id": "H001",
  "appliance_id": "A005",
  "interval_seconds": 10,
  "voltage": 230.12,
  "current": 0.7333,
  "power": 135.00,
  "energy_kwh": 0.0003750,
  "status": "ON",
  "simulated": true
}
```

Messages contain only IDs. The household name and flat number are never sent.

## Modules in `src/`

| File | Job |
|---|---|
| `config.py` | Reads settings from `.env` |
| `database.py` | Connects to PostgreSQL and holds the SQL queries |
| `setup_database.py` | Creates the database and imports the CSV |
| `energy_calculation.py` | Formulas for power, energy and cost |
| `data_validation.py` | Checks readings |
| `data_processing.py` | Pandas helpers, such as finding unbroken runs |
| `alerts.py` | Finds unusual use |
| `recommendations.py` | Creates energy-saving tips |
| `analysis.py` | Runs the alerts and tips, and saves the results |
| `monitoring.py` | Receives MQTT messages |
| `dashboard_ui.py` | Filters and chart style shared by the pages |

## Why it is built this way

**MQTT instead of a direct connection.** Wokwi runs in the cloud, so the free browser version cannot reach a program on your computer. Both sides can reach a public broker, so it passes messages between them.

**Python sets the time.** A simulated ESP32 can run slower than real time, so its clock would drift. The receiver uses the arrival time.

**The source is stored with each reading.** `simulated_csv` and `wokwi` readings are analysed together, but the dashboard can always tell them apart.

## Security

- Passwords are only in `.env`, which Git ignores.
- The app uses its own database login, `smart_energy_app`, not the admin login.
- Values are sent to PostgreSQL separately from the SQL text, which prevents SQL injection.
- The public broker has no password. Anyone who knows the topic could read messages or send false ones. A false but realistic reading would be accepted. For real data, use a private broker with a password and encryption.
