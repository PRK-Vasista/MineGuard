<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Firmware — Introduction

## What is this directory?

The **Firmware** folder contains all embedded software for the **MineGuard** wearable safety vest — Arduino sensor controller code, ESP32 MQTT bridge, and isolated hardware test sketches.

## Why is it kept?

MineGuard is a full-stack mining safety system. The firmware layer:

- Reads gas and environmental sensors on the vest (MQ-135, MQ-2, MQ-7, MQ-136, DHT22)
- Calibrates raw ADC values to PPM
- Triggers local buzzer alerts when thresholds are breached
- Logs readings to SD card when offline
- Sends telemetry to the ESP32 for Wi-Fi / MQTT upload to the control room

Without this directory, the software control room has no data source.

## What it contains

| Subfolder | Purpose |
|-----------|---------|
| **Production/Vest Main Controller/** | Main Arduino sketch — sensors, SD, ESP32 UART |
| **Production/Esp32 Mqtt Bridge/** | ESP32 Wi-Fi + MQTT publisher |
| **Tests/** | Individual sensor test sketches for bench validation |

## Hardware platform

| Board | Role |
|-------|------|
| Arduino (Uno/Nano compatible) | Sensor reading, buzzer, SD card, ESP32 UART |
| ESP32 | Wi-Fi connection, MQTT telemetry to control room |
| MicroSD module | Offline CSV backup (`VESTLOG.CSV`) |

## Who should read this?

- Embedded developers flashing or modifying vest firmware
- Hardware testers validating individual sensors before full integration
- Anyone tracing data from physical sensor to MQTT JSON payload

For pin maps, flash instructions, and test procedures, see **[README.md](README.md)** in this directory.
