# Project workflow

## Daily use

| Step | Command |
|---|---|
| 1. Activate the environment | `.venv-win\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (Linux, WSL) |
| 2. Start the dashboard | `streamlit run main.py` |
| 3. For live readings, start the receiver in a second terminal | `python -m src.monitoring` |
| 4. Start the simulation | Press Play in Wokwi |

## What happens to the data

```mermaid
flowchart TD
    A[Reading arrives] --> B{Is it valid?}
    B -- No --> C[Log the reason]
    B -- Yes --> D{Already stored?}
    D -- Yes --> E[Skip it]
    D -- No --> F[Store it]
    F --> G[Update the daily summary]
    G --> H[Find alerts and create tips]
    H --> I[Show on the dashboard]
```

## Changing the project

| To do this | Change this |
|---|---|
| Make alerts more or less sensitive | Limits at the top of `src/alerts.py` |
| Change how long an appliance may run | `max_continuous_hours` in the `appliances` table |
| Add an energy-saving tip | `src/recommendations.py` |
| Add a page | New file in `pages/`, and one line in `main.py` |
| Add a query | `src/database.py` |

Alerts and tips are saved in the database. After changing their rules, run `python -m src.setup_database` to update them.

After any change, run the tests: `python -m pytest`
