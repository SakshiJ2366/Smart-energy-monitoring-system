/*
  Smart Energy Monitoring System: ESP32 simulation for Wokwi

  EVERYTHING HERE IS SIMULATED. No real electricity is measured.
  Two potentiometers (knobs) stand in for the sensors:
    - voltage knob: stands in for a mains voltage sensor such as the ZMPT101B
    - load knob:    stands in for a current sensor such as the SCT-013 or ACS712
  Never connect an ESP32 directly to mains electricity.

  Every 10 seconds the ESP32:
    1. reads both knobs
    2. works out voltage, current, power and energy for 8 appliances
    3. prints them in the Serial Monitor
    4. sends one MQTT message per appliance, which src/monitoring.py receives

  Press the button to change the scenario:
    NORMAL -> HIGH -> LOW -> STANDBY -> FAULT
*/
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// ---------------------------------------------------------------- settings
const char* WIFI_NAME = "Wokwi-GUEST";        // Wokwi's virtual WiFi, no password
const char* MQTT_HOST = "broker.hivemq.com";  // public broker: send simulated data only
const int   MQTT_PORT = 1883;
const char* MQTT_TOPIC = "smart-energy/7efb485f88bd/readings";  // must match .env
const char* HOUSEHOLD_ID = "H001";

const int VOLTAGE_PIN = 34;
const int LOAD_PIN    = 35;
const int BUTTON_PIN  = 18;
const int ALERT_LED   = 2;
const unsigned long INTERVAL_MS = 10000;      // time between readings

// ---------------------------------------------------------------- appliances
struct Appliance {
  const char* id;
  const char* name;
  float watts;      // typical power when ON
  float standby;    // power when OFF
  float pfOn;       // power factors: the same values as in the database
  float pfOff;
  float maxWatts;   // the alert LED lights above this
};

const Appliance APPLIANCES[] = {
  {"A001", "Fan",               65, 0.0, 0.95, 1.00,   90},
  {"A002", "Air Conditioner", 1000, 3.0, 0.95, 0.50, 1700},
  {"A003", "Television",        95, 1.2, 0.90, 0.50,  130},
  {"A004", "Lights",            60, 0.0, 0.90, 1.00,  120},
  {"A005", "Refrigerator",     135, 3.5, 0.80, 0.60,  260},
  {"A006", "Washing Machine",  230, 1.0, 0.75, 0.50,  650},
  {"A007", "Water Heater",    2000, 0.0, 1.00, 1.00, 2200},
  {"A008", "Laptop",            55, 0.8, 0.65, 0.50,   90},
};
const int COUNT = sizeof(APPLIANCES) / sizeof(APPLIANCES[0]);

// ---------------------------------------------------------------- scenarios
// Which appliances are ON, in the same order as the list above.
struct Scenario {
  const char* name;
  bool on[COUNT];
};

const Scenario SCENARIOS[] = {
  //            Fan AC TV Lights Fridge Washer Heater Laptop
  {"NORMAL",  {  1, 0, 1, 1,     1,     0,     0,     1 }},
  {"HIGH",    {  1, 1, 1, 1,     1,     1,     1,     1 }},
  {"LOW",     {  0, 0, 0, 1,     1,     0,     0,     0 }},
  {"STANDBY", {  0, 0, 0, 0,     0,     0,     0,     0 }},
  {"FAULT",   {  1, 0, 1, 1,     1,     0,     0,     1 }},   // refrigerator uses far too much
};
const int SCENARIO_COUNT = sizeof(SCENARIOS) / sizeof(SCENARIOS[0]);
const int FAULT_SCENARIO = 4;
const int REFRIGERATOR = 4;

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
int scenario = 0;
int lastButton = HIGH;
unsigned long lastButtonChange = 0;
unsigned long lastReading = 0;
unsigned long lastConnectAttempt = 0;

// A small random change, so that the readings are not all identical.
float noise(float percent) {
  return 1.0 + random(-1000, 1001) / 1000.0 * percent / 100.0;
}

// Connects WiFi and MQTT without stopping the rest of the program for long.
void keepConnected() {
  if (mqtt.connected() || millis() - lastConnectAttempt < 5000) return;
  lastConnectAttempt = millis();
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Waiting for WiFi...");
    return;
  }
  // The broker needs a different client name for every connected device.
  String clientId = "smart-energy-" + String((uint32_t)esp_random(), HEX);
  if (mqtt.connect(clientId.c_str())) {
    Serial.println("Connected to the MQTT broker.");
  } else {
    Serial.printf("MQTT connection failed (code %d). Trying again soon.\n", mqtt.state());
  }
}

void checkButton() {
  int button = digitalRead(BUTTON_PIN);
  // Ignore changes within 50 ms: a button "bounces" when it is pressed.
  if (button != lastButton && millis() - lastButtonChange > 50) {
    lastButtonChange = millis();
    lastButton = button;
    if (button == LOW) {
      scenario = (scenario + 1) % SCENARIO_COUNT;
      Serial.printf("\n>>> Scenario changed to %s\n", SCENARIOS[scenario].name);
    }
  }
}

void sendReading(const Appliance& a, bool on, float voltage, float current, float power, double energy) {
  if (!mqtt.connected()) {
    Serial.println("    not sent: no MQTT connection");
    return;
  }
  JsonDocument doc;
  doc["household_id"] = HOUSEHOLD_ID;
  doc["appliance_id"] = a.id;
  doc["interval_seconds"] = INTERVAL_MS / 1000;
  // serialized() keeps a fixed number of decimal places in the message.
  doc["voltage"] = serialized(String(voltage, 2));
  doc["current"] = serialized(String(current, 4));
  doc["power"] = serialized(String(power, 2));
  doc["energy_kwh"] = serialized(String(energy, 7));
  doc["status"] = on ? "ON" : "OFF";
  doc["simulated"] = true;
  char message[256];
  serializeJson(doc, message, sizeof(message));
  if (!mqtt.publish(MQTT_TOPIC, message)) Serial.println("    not sent: publish failed");
}

void takeReadings() {
  // The ESP32 turns each knob position into a number from 0 to 4095.
  float voltage = 200.0 + analogRead(VOLTAGE_PIN) / 4095.0 * 50.0;   // 200 to 250 V
  float load    = 0.5 + analogRead(LOAD_PIN) / 4095.0;               // 0.5 to 1.5 times normal
  float total = 0;
  bool tooHigh = false;

  Serial.printf("\n[SIMULATED] scenario %s, supply %.1f V, load x%.2f\n", SCENARIOS[scenario].name, voltage, load);
  for (int i = 0; i < COUNT; i++) {
    const Appliance& a = APPLIANCES[i];
    bool on = SCENARIOS[scenario].on[i];
    float pf = on ? a.pfOn : a.pfOff;
    float watts = on ? a.watts * load * noise(3) : a.standby * noise(5);
    if (on && scenario == FAULT_SCENARIO && i == REFRIGERATOR) watts = 400 * noise(3);
    // A water heater cannot go far above its rating, whatever the knob says.
    if (scenario != FAULT_SCENARIO) watts = min(watts, a.maxWatts * 0.98f);

    // The simulated sensors give voltage and current. Power is calculated from them,
    // using rounded values so that the Python check gets the same answer.
    float v = roundf(voltage * noise(0.2) * 100) / 100;
    float current = roundf(watts / (v * pf) * 10000) / 10000;
    float power = roundf(v * current * pf * 100) / 100;
    double energy = (double)power * (INTERVAL_MS / 1000.0) / 3600.0 / 1000.0;   // kWh
    total += power;
    if (power > a.maxWatts) tooHigh = true;

    Serial.printf("  %-16s %-3s  %6.1f V  %7.4f A  %8.2f W  %.6f kWh\n", a.name, on ? "ON" : "OFF", v, current, power, energy);
    sendReading(a, on, v, current, power, energy);
  }
  Serial.printf("  Total power: %.1f W\n", total);
  digitalWrite(ALERT_LED, tooHigh ? HIGH : LOW);
  if (tooHigh) Serial.println("  WARNING: an appliance is above its normal maximum power.");
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);   // reads LOW while the button is pressed
  pinMode(ALERT_LED, OUTPUT);
  randomSeed(esp_random());
  Serial.println("Smart Energy Monitoring System: SIMULATED readings only");
  WiFi.begin(WIFI_NAME, "", 6);        // channel 6 makes the Wokwi connection faster
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);
}

void loop() {
  keepConnected();
  mqtt.loop();
  checkButton();
  if (millis() - lastReading >= INTERVAL_MS) {
    lastReading = millis();
    takeReadings();
  }
  delay(10);
}
