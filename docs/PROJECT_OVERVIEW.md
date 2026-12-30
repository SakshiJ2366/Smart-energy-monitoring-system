# Project overview

## What the project does

It collects electricity readings for each appliance in a home, stores them, and turns them into answers:

- How much electricity did we use, and what will it cost?
- Which appliance uses the most?
- Did anything unusual happen?
- How can we use less?

## Why it is useful

A normal electricity bill arrives once a month and shows one total. It cannot tell you that the water heater was left on for three hours, or that the refrigerator is failing.

The dataset has a good example. On 27 October 2026 the home used 9.15 kWh, which is a normal day. But the refrigerator had run for 12 hours without a break and used twice its usual energy. Only appliance-level monitoring shows this.

## The tools, in simple words

| Tool | What it is | Its job here |
|---|---|---|
| **ESP32** | A small, cheap computer chip with WiFi | Reads sensors and sends readings |
| **Wokwi** | A website that simulates electronics | Lets us run an ESP32 without buying one |
| **MQTT** | A simple way for devices to send short messages | Carries readings from Wokwi to Python |
| **Python** | A programming language | Checks readings, finds alerts, builds the dashboard |
| **PostgreSQL** | A database: organised, long-term storage | Keeps every reading and stops duplicates |
| **Streamlit** | A Python tool for making web pages | Shows the dashboard |

## What is real and what is simulated

| Part | Status |
|---|---|
| Dataset | Simulated by a program |
| ESP32, sensors and WiFi | Simulated in Wokwi |
| MQTT messages, database, calculations, dashboard | Really working software |
| Connection to a real electricity meter | Not built |
