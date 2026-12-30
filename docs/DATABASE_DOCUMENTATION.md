# Database

## Why PostgreSQL

A CSV file is fine for looking at old data. A database is better when new readings keep arriving, because it can:

- refuse duplicate or impossible rows
- let the receiver write while the dashboard reads
- find rows quickly using indexes

## Tables and relationships

```mermaid
erDiagram
    households ||--o{ appliances : owns
    appliances ||--o{ energy_readings : has
    appliances ||--o{ daily_energy_summary : "is summarised in"
    households ||--o{ alerts : receives
    appliances |o--o{ alerts : causes
    households ||--o{ energy_recommendations : receives
    appliances |o--o{ energy_recommendations : "is about"
```

| Table | One row is | Key columns |
|---|---|---|
| `households` | a home | `household_id`, `electricity_rate` |
| `appliances` | an appliance | `appliance_id`, power factors, limits for alerts |
| `energy_readings` | one appliance at one time | `reading_time`, `voltage`, `current_a`, `power_w`, `energy_kwh`, `estimated_cost`, `status`, `source` |
| `daily_energy_summary` | one appliance on one day | `total_energy_kwh`, `total_cost`, `usage_hours` |
| `alerts` | one unusual event | `severity`, `reason`, `recommended_action` |
| `energy_recommendations` | one tip | `title`, `reason`, savings |

`appliance_id` is empty for alerts and tips about the whole home.

## Rules that protect the data

| Rule | Example |
|---|---|
| Primary key | Every reading has its own `reading_id` |
| Foreign key | A reading must belong to an appliance that exists, in the right household |
| Unique | One reading per appliance at any moment |
| Check | Voltage cannot be negative, and status must be ON or OFF |

## SQL files

| File | What it does |
|---|---|
| `01_create_database.sql` | Creates the login and database (`psql` only) |
| `02_create_tables.sql` | Creates the six tables |
| `03_constraints_indexes.sql` | Adds rules, indexes and the daily summary function |
| `04_import_historical_data.sql` | Imports the CSV |
| `05_sample_queries.sql` | Example queries to learn from |

`python -m src.setup_database` does all the setup. It uses files 02 to 04 directly and does the same work as 01.

To run the example queries (on Windows, `psql` is in `C:\Program Files\PostgreSQL\18\bin`):

```
psql -h localhost -U smart_energy_app -d smart_energy_db -f database/05_sample_queries.sql
```

## Removing Wokwi readings

To go back to only the 30-day dataset, run this in `psql` or pgAdmin:

```sql
DELETE FROM energy_readings WHERE source = 'wokwi';
DELETE FROM daily_energy_summary;
```

Then run `python -m src.setup_database` to calculate the summaries, alerts and tips again.
