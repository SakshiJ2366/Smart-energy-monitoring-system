-- 02: create the six tables. Safe to run more than once.
-- Relationships, checks and indexes are added in 03_constraints_indexes.sql.

-- One row per home.
CREATE TABLE IF NOT EXISTS households (
    household_id      VARCHAR(10)   PRIMARY KEY,
    household_name    VARCHAR(100)  NOT NULL,
    flat_number       VARCHAR(20)   NOT NULL,
    electricity_rate  NUMERIC(8,2)  NOT NULL DEFAULT 8.00,   -- INR per kWh
    created_at        TIMESTAMPTZ   NOT NULL DEFAULT now()
);

-- One row per appliance. The limits here are used by validation and alerts.
CREATE TABLE IF NOT EXISTS appliances (
    appliance_id          VARCHAR(10)   PRIMARY KEY,
    household_id          VARCHAR(10)   NOT NULL,
    appliance_name        VARCHAR(50)   NOT NULL,
    power_factor_on       NUMERIC(4,2)  NOT NULL,   -- power = V x I x power factor
    power_factor_off      NUMERIC(4,2)  NOT NULL,   -- used for standby power
    max_power_w           NUMERIC(8,2)  NOT NULL,   -- above this, raise an alert
    max_continuous_hours  NUMERIC(5,2)  NOT NULL    -- longer unbroken runs raise an alert
);

-- One row per appliance per reading. Historical and ESP32 readings share this table.
CREATE TABLE IF NOT EXISTS energy_readings (
    reading_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    household_id      VARCHAR(10)    NOT NULL,
    appliance_id      VARCHAR(10)    NOT NULL,
    reading_time      TIMESTAMPTZ    NOT NULL,
    interval_seconds  INTEGER        NOT NULL,      -- period this reading covers
    voltage           NUMERIC(6,2)   NOT NULL,      -- V
    current_a         NUMERIC(9,4)   NOT NULL,      -- A
    power_w           NUMERIC(10,2)  NOT NULL,      -- W
    energy_kwh        NUMERIC(12,6)  NOT NULL,
    electricity_rate  NUMERIC(8,2)   NOT NULL,      -- rate when the reading was stored
    estimated_cost    NUMERIC(12,6)  NOT NULL,      -- INR
    status            VARCHAR(3)     NOT NULL,      -- ON or OFF
    source            VARCHAR(20)    NOT NULL       -- where the reading came from
);

-- One row per appliance per day, calculated from energy_readings.
CREATE TABLE IF NOT EXISTS daily_energy_summary (
    household_id      VARCHAR(10)    NOT NULL,
    appliance_id      VARCHAR(10)    NOT NULL,
    summary_date      DATE           NOT NULL,
    total_energy_kwh  NUMERIC(12,6)  NOT NULL,
    total_cost        NUMERIC(12,6)  NOT NULL,
    usage_hours       NUMERIC(6,2)   NOT NULL,      -- hours ON
    monitored_hours   NUMERIC(6,2)   NOT NULL,      -- hours covered by readings
    max_power_w       NUMERIC(10,2)  NOT NULL,
    PRIMARY KEY (appliance_id, summary_date)
);

-- appliance_id is empty when an alert is about the whole home.
CREATE TABLE IF NOT EXISTS alerts (
    alert_id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    household_id        VARCHAR(10)  NOT NULL,
    appliance_id        VARCHAR(10),
    alert_date          DATE         NOT NULL,
    alert_type          VARCHAR(40)  NOT NULL,
    severity            VARCHAR(6)   NOT NULL,
    reason              TEXT         NOT NULL,
    recommended_action  TEXT         NOT NULL,
    detected_at         TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS energy_recommendations (
    recommendation_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    household_id          VARCHAR(10)    NOT NULL,
    appliance_id          VARCHAR(10),
    title                 VARCHAR(150)   NOT NULL,
    reason                TEXT           NOT NULL,
    monthly_saving_kwh    NUMERIC(10,2)  NOT NULL,   -- estimate for 30 days
    monthly_saving_cost   NUMERIC(10,2)  NOT NULL,   -- INR
    created_at            TIMESTAMPTZ    NOT NULL DEFAULT now()
);
