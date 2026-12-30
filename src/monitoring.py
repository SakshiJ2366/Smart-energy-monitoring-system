"""Receives simulated ESP32 readings over MQTT, checks them and stores them.

Run from the project's main folder:  python -m src.monitoring

Wokwi ESP32 -> MQTT broker -> this program -> validation -> PostgreSQL
"""
import json
import logging
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import paho.mqtt.client as mqtt

from src import config
from src import database as db
from src.analysis import refresh_analysis
from src.data_validation import validate_reading
from src.energy_calculation import calculate_cost

SOURCE = "wokwi"              # marks these readings as simulated by Wokwi
MAX_MESSAGE_BYTES = 1024
REFRESH_SECONDS = 60          # how often summaries, alerts and tips are updated
LOCAL_TIME = ZoneInfo(config.TIMEZONE)
log = logging.getLogger("monitoring")


def parse_message(payload, received_at):
    """Turn a message into a reading. Raises ValueError if it is not usable JSON.

    The arrival time is used as the reading time, because a simulated ESP32 can
    run slower than real time and its clock would drift.
    """
    if len(payload) > MAX_MESSAGE_BYTES:
        raise ValueError("The message is too large.")
    try:
        reading = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("The message is not valid JSON.") from error
    if not isinstance(reading, dict):
        raise ValueError("The message is not a JSON object.")
    if reading.get("simulated") is not True:
        raise ValueError("Only readings marked as simulated are accepted from this source.")
    reading["reading_time"] = received_at.replace(microsecond=0)
    return reading


def process_message(conn, payload, appliances, received_at=None):
    """Validate and store one message. Returns (result, details).

    result is "stored", "duplicate" or "rejected".
    """
    try:
        reading = parse_message(payload, received_at or datetime.now(timezone.utc))
    except ValueError as error:
        return "rejected", str(error)
    errors = validate_reading(reading, appliances)
    if errors:
        return "rejected", " ".join(errors)
    # The cost is always calculated here, using the rate saved in the database.
    rate = appliances[reading["appliance_id"]]["electricity_rate"]
    cost = round(calculate_cost(reading["energy_kwh"], rate), 6)
    if not db.insert_reading(conn, reading, rate, cost, SOURCE):
        return "duplicate", f"{reading['appliance_id']} already has a reading for this second."
    return "stored", f"{appliances[reading['appliance_id']]['appliance_name']}: {reading['power']:.1f} W"


class Receiver:
    """Keeps the counts and refreshes the analysis from time to time."""

    def __init__(self):
        self.counts = {"stored": 0, "duplicate": 0, "rejected": 0}
        self.changed_households = set()
        self.first_date = None
        self.last_refresh = time.monotonic()

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("The MQTT broker refused the connection: %s", reason_code)
            return
        client.subscribe(config.get("MQTT_TOPIC"), qos=1)
        log.info("Connected. Waiting for simulated readings on %s", config.get("MQTT_TOPIC"))

    def on_disconnect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.warning("Connection to the MQTT broker lost (%s). Trying again.", reason_code)

    def on_message(self, client, userdata, message):
        if message.retain:       # an old message kept by the broker is not a live reading
            log.warning("Ignored an old message kept by the broker.")
            return
        received = datetime.now(timezone.utc)
        try:
            with db.connect() as conn:
                appliances = db.get_appliances(conn)
                result, details = process_message(conn, message.payload, appliances, received)
        except db.DatabaseError as error:
            log.error("A reading was NOT stored. %s", error)
            return
        self.counts[result] += 1
        log.log(logging.INFO if result == "stored" else logging.WARNING, "%s: %s", result.upper(), details)
        if result == "stored":
            self.changed_households.add(json.loads(message.payload)["household_id"])
            self.first_date = self.first_date or received.astimezone(LOCAL_TIME).date()

    def refresh(self, force=False):
        """Update the daily summary, alerts and recommendations after new readings."""
        if not self.changed_households or (not force and time.monotonic() - self.last_refresh < REFRESH_SECONDS):
            return
        self.last_refresh = time.monotonic()
        try:
            with db.connect() as conn:
                db.refresh_daily_summary(conn, self.first_date, datetime.now(LOCAL_TIME).date())
                for household_id in self.changed_households:
                    alerts, tips = refresh_analysis(conn, household_id)
                    log.info("Analysis updated: %d alerts, %d recommendations", alerts, tips)
        except db.DatabaseError as error:
            log.error("The analysis was not updated and will be tried again. %s", error)
            return
        self.changed_households.clear()
        self.first_date = None


def main():
    config.LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(config.LOG_DIR / "monitoring.log", encoding="utf-8")])
    receiver = Receiver()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect, client.on_disconnect, client.on_message = receiver.on_connect, receiver.on_disconnect, receiver.on_message
    try:
        with db.connect() as conn:       # stop early if the database is not ready
            db.get_appliances(conn)
        client.connect(config.get("MQTT_HOST"), int(config.get("MQTT_PORT", "1883")), keepalive=30)
    except (db.DatabaseError, RuntimeError, ValueError, OSError) as error:
        raise SystemExit(f"Could not start: {error}")
    try:
        while True:
            if client.loop(timeout=1.0) != mqtt.MQTT_ERR_SUCCESS:
                time.sleep(3)
                try:
                    client.reconnect()
                except OSError as error:
                    log.warning("The MQTT broker is not reachable: %s", error)
            receiver.refresh()
    except KeyboardInterrupt:
        pass
    finally:
        receiver.refresh(force=True)
        client.disconnect()
        log.info("Stopped. %s", receiver.counts)


if __name__ == "__main__":
    main()
