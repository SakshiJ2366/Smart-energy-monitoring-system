# ESP32 and Wokwi guide

**Everything in this guide is simulated.** Wokwi does not measure real electricity.

## The circuit

Wokwi has no mains voltage or current sensors, so knobs stand in for them.

| Part | ESP32 pin | Job |
|---|---|---|
| Voltage knob | 34 | Sets the supply, 200 to 250 V |
| Load knob | 35 | Sets how hard the appliances work, 0.5 to 1.5 times normal |
| Blue button | 18 | Changes the scenario |
| Red LED | 2 | Lights when an appliance is above its normal maximum |

| Scenario | What is on |
|---|---|
| NORMAL | Fan, TV, lights, refrigerator, laptop |
| HIGH | Everything |
| LOW | Lights and refrigerator |
| STANDBY | Nothing, only standby power |
| FAULT | As NORMAL, but the refrigerator uses about 400 W |

## Run it in the browser (easiest)

1. Go to https://wokwi.com and create a new **ESP32** project that uses **Arduino**.
2. Replace the contents of the project's `.ino` file with `esp32/wokwi/sketch.ino`.
3. Open the `diagram.json` tab and replace its contents with `esp32/wokwi/diagram.json`.
4. Open the **Library Manager** tab and add **PubSubClient** and **ArduinoJson**. (Or add a file named `libraries.txt` with the contents of `esp32/wokwi/libraries.txt`.)
5. On your computer, start the receiver: `python -m src.monitoring`
6. Press the green **Play** button in Wokwi.

In Wokwi's Serial Monitor you should see `Connected to the MQTT broker.` and then readings every 10 seconds. The receiver should show `STORED` lines.

Now open **Live Monitoring** in the dashboard and turn on the refresh option. Turn the knobs and press the button to see the values change.

Press **Ctrl+C** in the receiver's terminal to stop it. It updates the alerts and tips before it closes.

## Run it in VS Code (optional)

You need the Wokwi extension with a licence, and `arduino-cli` to build the program. `wokwi.toml` is used only here.

Arduino requires the folder to have the same name as the sketch, so copy it into a folder called `sketch` first. In PowerShell, from the project's main folder:

```powershell
arduino-cli core install esp32:esp32
arduino-cli lib install PubSubClient ArduinoJson
mkdir esp32\wokwi\build\sketch
copy esp32\wokwi\sketch.ino esp32\wokwi\build\sketch\
arduino-cli compile --fqbn esp32:esp32:esp32 --output-dir esp32\wokwi\build esp32\wokwi\build\sketch
```

Then open `esp32/wokwi` in VS Code and run **Wokwi: Start Simulator**.

## Problems

| Problem | What to try |
|---|---|
| `Waiting for WiFi...` keeps appearing | Stop and start the simulation |
| `MQTT connection failed` | The public broker may be busy. The ESP32 tries again every 5 seconds |
| Wokwi sends, but nothing is `STORED` | Check that `MQTT_TOPIC` is the same in `.env` and `sketch.ino` |
| `REJECTED` lines | The line gives the reason |

## Using a private topic

Anyone who knows the topic name can read the messages. To use your own, change the middle part of `MQTT_TOPIC` in `.env`, `.env.example` and `sketch.ino` to the same random text.

## Moving to a real ESP32 later

You would need suitable isolated sensors, calibration, and a private MQTT broker. You would also need a new `source` value in the database and a small change in `monitoring.py`, which accepts only simulated readings for now.

**Mains electricity can kill. A qualified electrician must do any mains wiring.**
