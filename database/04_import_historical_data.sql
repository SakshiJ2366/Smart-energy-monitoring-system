-- 04: import the 30-day simulated CSV. Safe to run more than once.
--
-- "python -m src.setup_database" runs this file for you, after checking the CSV.
-- To run it by hand, use psql from the project's main folder:
--   psql -h localhost -U smart_energy_app -d smart_energy_db -f database/04_import_historical_data.sql
--
-- The CSV is only read, never changed.

BEGIN;
SET LOCAL TIME ZONE 'Asia/Kolkata';   -- CSV times are Indian local times

-- A temporary table with the same 14 columns as the CSV. It disappears at COMMIT.
CREATE TEMP TABLE staging (
    household_id text, household_name text, flat_number text, "timestamp" timestamp,
    appliance_id text, appliance_name text, voltage numeric, current numeric, power numeric,
    energy_kwh numeric, daily_usage_hours numeric, electricity_rate numeric,
    estimated_cost numeric, status text
) ON COMMIT DROP;

\copy staging FROM 'data/household_energy_data.csv' WITH (FORMAT csv, HEADER true)

INSERT INTO households (household_id, household_name, flat_number, electricity_rate)
SELECT DISTINCT household_id, household_name, flat_number, electricity_rate FROM staging
ON CONFLICT (household_id) DO NOTHING;

-- Power factors and maximum power come from reports/data_validation_report.md and the
-- simulation settings. The longest normal run is a chosen limit for alerts.
INSERT INTO appliances (appliance_id, household_id, appliance_name,
                        power_factor_on, power_factor_off, max_power_w, max_continuous_hours)
SELECT DISTINCT s.appliance_id, s.household_id, s.appliance_name,
       v.pf_on, v.pf_off, v.max_w, v.max_h
FROM staging s
JOIN (VALUES
    ('A001', 0.95, 1.00,   90, 12.0),   -- Fan
    ('A002', 0.95, 0.50, 1700,  8.5),   -- Air Conditioner
    ('A003', 0.90, 0.50,  130,  6.0),   -- Television
    ('A004', 0.90, 1.00,  120,  8.0),   -- Lights
    ('A005', 0.80, 0.60,  260,  2.0),   -- Refrigerator: a normal compressor run is under 30 minutes
    ('A006', 0.75, 0.50,  650,  2.0),   -- Washing Machine
    ('A007', 1.00, 1.00, 2200,  1.0),   -- Water Heater
    ('A008', 0.65, 0.50,   90,  6.0)    -- Laptop
) AS v (id, pf_on, pf_off, max_w, max_h) ON v.id = s.appliance_id
ON CONFLICT (appliance_id) DO NOTHING;

-- ON CONFLICT skips readings that are already stored, so nothing is duplicated.
-- daily_usage_hours is left out on purpose: it is a daily total repeated on every
-- row, so daily_energy_summary calculates it instead.
INSERT INTO energy_readings (household_id, appliance_id, reading_time, interval_seconds, voltage,
                             current_a, power_w, energy_kwh, electricity_rate, estimated_cost, status, source)
SELECT household_id, appliance_id, "timestamp"::timestamptz, 300, voltage,
       current, power, energy_kwh, electricity_rate, estimated_cost, status, 'simulated_csv'
FROM staging
ON CONFLICT (appliance_id, reading_time) DO NOTHING;

SELECT refresh_daily_summary(MIN("timestamp")::date, MAX("timestamp")::date) FROM staging;

COMMIT;
