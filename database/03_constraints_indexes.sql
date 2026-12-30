-- 03: relationships, rules, indexes and the daily summary function.
-- Every constraint is dropped and re-added, so this file is safe to run again.

-- ---------------------------------------------------------------- 1. Clear old versions
-- Foreign keys go first because they depend on the unique constraints.
ALTER TABLE energy_recommendations DROP CONSTRAINT IF EXISTS fk_recommendations_household,
                                   DROP CONSTRAINT IF EXISTS fk_recommendations_appliance;
ALTER TABLE alerts                 DROP CONSTRAINT IF EXISTS fk_alerts_household,
                                   DROP CONSTRAINT IF EXISTS fk_alerts_appliance;
ALTER TABLE daily_energy_summary   DROP CONSTRAINT IF EXISTS fk_summary_appliance;
ALTER TABLE energy_readings        DROP CONSTRAINT IF EXISTS fk_readings_appliance;
ALTER TABLE appliances             DROP CONSTRAINT IF EXISTS fk_appliances_household;

-- ---------------------------------------------------------------- 2. Unique rules
ALTER TABLE appliances
    DROP CONSTRAINT IF EXISTS uq_appliance_name,
    DROP CONSTRAINT IF EXISTS uq_appliance_household,
    ADD  CONSTRAINT uq_appliance_name      UNIQUE (household_id, appliance_name),
    -- Lets other tables check that the appliance belongs to the household.
    ADD  CONSTRAINT uq_appliance_household UNIQUE (appliance_id, household_id);

-- The duplicate guard: an appliance has at most one reading at any moment.
ALTER TABLE energy_readings
    DROP CONSTRAINT IF EXISTS uq_reading,
    ADD  CONSTRAINT uq_reading UNIQUE (appliance_id, reading_time);

-- NULLS NOT DISTINCT (PostgreSQL 15+) also blocks repeats of whole-home rows,
-- where appliance_id is NULL.
ALTER TABLE alerts
    DROP CONSTRAINT IF EXISTS uq_alert,
    ADD  CONSTRAINT uq_alert UNIQUE NULLS NOT DISTINCT (household_id, appliance_id, alert_date, alert_type);
ALTER TABLE energy_recommendations
    DROP CONSTRAINT IF EXISTS uq_recommendation,
    ADD  CONSTRAINT uq_recommendation UNIQUE (household_id, title);

-- ---------------------------------------------------------------- 3. Foreign keys
ALTER TABLE appliances
    ADD CONSTRAINT fk_appliances_household FOREIGN KEY (household_id) REFERENCES households (household_id);
ALTER TABLE energy_readings
    ADD CONSTRAINT fk_readings_appliance FOREIGN KEY (appliance_id, household_id)
        REFERENCES appliances (appliance_id, household_id);
ALTER TABLE daily_energy_summary
    ADD CONSTRAINT fk_summary_appliance FOREIGN KEY (appliance_id, household_id)
        REFERENCES appliances (appliance_id, household_id);
ALTER TABLE alerts
    ADD CONSTRAINT fk_alerts_household FOREIGN KEY (household_id) REFERENCES households (household_id),
    ADD CONSTRAINT fk_alerts_appliance FOREIGN KEY (appliance_id, household_id)
        REFERENCES appliances (appliance_id, household_id);
ALTER TABLE energy_recommendations
    ADD CONSTRAINT fk_recommendations_household FOREIGN KEY (household_id) REFERENCES households (household_id),
    ADD CONSTRAINT fk_recommendations_appliance FOREIGN KEY (appliance_id, household_id)
        REFERENCES appliances (appliance_id, household_id);

-- ---------------------------------------------------------------- 4. Value checks
ALTER TABLE households
    DROP CONSTRAINT IF EXISTS ck_household_rate,
    ADD  CONSTRAINT ck_household_rate CHECK (electricity_rate >= 0);
ALTER TABLE appliances
    DROP CONSTRAINT IF EXISTS ck_appliance_limits,
    ADD  CONSTRAINT ck_appliance_limits CHECK (
        power_factor_on > 0 AND power_factor_on <= 1 AND
        power_factor_off > 0 AND power_factor_off <= 1 AND
        max_power_w > 0 AND max_continuous_hours > 0);
ALTER TABLE energy_readings
    DROP CONSTRAINT IF EXISTS ck_reading_values,
    DROP CONSTRAINT IF EXISTS ck_reading_status,
    DROP CONSTRAINT IF EXISTS ck_reading_source,
    ADD  CONSTRAINT ck_reading_values CHECK (
        interval_seconds > 0 AND voltage >= 0 AND current_a >= 0 AND
        power_w >= 0 AND energy_kwh >= 0 AND electricity_rate >= 0 AND estimated_cost >= 0),
    ADD  CONSTRAINT ck_reading_status CHECK (status IN ('ON', 'OFF')),
    -- Both sources are simulated. Add a new value here for a real meter.
    ADD  CONSTRAINT ck_reading_source CHECK (source IN ('simulated_csv', 'wokwi'));
ALTER TABLE alerts
    DROP CONSTRAINT IF EXISTS ck_alert_severity,
    ADD  CONSTRAINT ck_alert_severity CHECK (severity IN ('Low', 'Medium', 'High'));

-- ---------------------------------------------------------------- 5. Indexes
-- uq_reading already indexes (appliance_id, reading_time). These cover
-- searches by time for a whole household, and by source.
CREATE INDEX IF NOT EXISTS ix_readings_household_time ON energy_readings (household_id, reading_time);
CREATE INDEX IF NOT EXISTS ix_readings_source_time    ON energy_readings (source, reading_time DESC);
CREATE INDEX IF NOT EXISTS ix_summary_household_date  ON daily_energy_summary (household_id, summary_date);

-- ---------------------------------------------------------------- 6. Daily summary
-- Recalculates the summary for a date range from the readings.
-- Days are counted in Indian time, whatever the client's time zone.
CREATE OR REPLACE FUNCTION refresh_daily_summary(from_date DATE, to_date DATE)
RETURNS void LANGUAGE sql AS $$
    INSERT INTO daily_energy_summary AS s
        (household_id, appliance_id, summary_date, total_energy_kwh, total_cost,
         usage_hours, monitored_hours, max_power_w)
    SELECT household_id, appliance_id,
           (reading_time AT TIME ZONE 'Asia/Kolkata')::date,
           SUM(energy_kwh), SUM(estimated_cost),
           COALESCE(SUM(interval_seconds) FILTER (WHERE status = 'ON'), 0) / 3600.0,
           SUM(interval_seconds) / 3600.0,
           MAX(power_w)
    FROM energy_readings
    WHERE reading_time >= from_date::timestamp AT TIME ZONE 'Asia/Kolkata'
      AND reading_time <  (to_date + 1)::timestamp AT TIME ZONE 'Asia/Kolkata'
    GROUP BY 1, 2, 3
    ON CONFLICT (appliance_id, summary_date) DO UPDATE SET
        total_energy_kwh = EXCLUDED.total_energy_kwh,
        total_cost       = EXCLUDED.total_cost,
        usage_hours      = EXCLUDED.usage_hours,
        monitored_hours  = EXCLUDED.monitored_hours,
        max_power_w      = EXCLUDED.max_power_w;
$$;
