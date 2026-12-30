-- 05: example queries for learning. They only read data.
--   psql -h localhost -U smart_energy_app -d smart_energy_db -f database/05_sample_queries.sql

SET TIME ZONE 'Asia/Kolkata';

-- 1. How many readings are stored, by source?
SELECT source, COUNT(*) AS readings, MIN(reading_time) AS first_reading, MAX(reading_time) AS last_reading
FROM energy_readings GROUP BY source;

-- 2. Total energy and cost for each appliance, using a JOIN to get the name.
SELECT a.appliance_name, ROUND(SUM(s.total_energy_kwh), 2) AS kwh, ROUND(SUM(s.total_cost), 2) AS cost_inr
FROM daily_energy_summary s JOIN appliances a USING (appliance_id)
GROUP BY a.appliance_name ORDER BY kwh DESC;

-- 3. The five days with the highest consumption.
SELECT summary_date, ROUND(SUM(total_energy_kwh), 2) AS kwh
FROM daily_energy_summary GROUP BY summary_date ORDER BY kwh DESC LIMIT 5;

-- 4. Energy used in each hour of the day.
SELECT EXTRACT(HOUR FROM reading_time)::int AS hour, ROUND(SUM(energy_kwh), 2) AS kwh
FROM energy_readings GROUP BY hour ORDER BY hour;

-- 5. Standby energy: power used while the appliance is OFF.
SELECT a.appliance_name, ROUND(SUM(r.energy_kwh), 2) AS standby_kwh
FROM energy_readings r JOIN appliances a USING (appliance_id)
WHERE r.status = 'OFF' AND r.power_w > 0 GROUP BY a.appliance_name ORDER BY standby_kwh DESC;

-- 6. The latest reading of each appliance.
SELECT DISTINCT ON (r.appliance_id) a.appliance_name, r.reading_time, r.power_w, r.status, r.source
FROM energy_readings r JOIN appliances a USING (appliance_id)
ORDER BY r.appliance_id, r.reading_time DESC;

-- 7. Alerts, newest first.
SELECT alert_date, severity, COALESCE(a.appliance_name, 'Whole home') AS appliance, alert_type, reason
FROM alerts LEFT JOIN appliances a USING (appliance_id) ORDER BY alert_date DESC;
