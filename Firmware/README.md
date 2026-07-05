<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Firmware — Technical Guide

## Folder structure

```
Firmware/
├── Introduction.md
├── README.md
├── Production/
│   ├── Vest Main Controller/
│   │   ├── Vest_Main_V5.ino       ← Main production sketch
│   │   ├── mq_calibration.h       ← ADC → PPM calibration (EEPROM R0)
│   │   ├── sd_logger.h            ← SD card CSV offline logging
│   │   └── esp32_link.h           ← UART protocol to ESP32
│   └── Esp32 Mqtt Bridge/
│       ├── Esp32_Mqtt_Bridge.ino  ← Wi-Fi + MQTT publisher
│       └── secrets.h.example      ← Copy to secrets.h (gitignored)
└── Tests/
    ├── DHT22 Test/DHT22_Test.ino
    ├── MQ Sensors Test/Sensor_Test.ino
    └── MQ136 Test/MQ136_Test.ino
```

## Prerequisites

| Requirement | Version / notes |
|-------------|-----------------|
| Arduino IDE or PlatformIO | 2.x recommended |
| Arduino AVR core | For Vest Main Controller |
| ESP32 board package | For MQTT bridge |
| Libraries (Arduino) | DHT sensor library, SD (SPI) |
| Hardware | Arduino, ESP32, MQ sensors, DHT22, SD module, buzzer |
| USB cable | Flash + serial monitor at 115200 baud |

## Pin map — Vest Main Controller

| Pin | Component |
|-----|-----------|
| A0 | MQ-135 (air quality) |
| A1 | MQ-2 (methane / smoke) |
| A2 | MQ-7 (carbon monoxide) |
| A3 | DHT22 (temperature / humidity) |
| A4 | MQ-136 (hydrogen sulphide) |
| D2 | Buzzer (active alert) |
| D4 | SD card CS |
| D5 | ESP32 RX (Arduino TX) |
| D6 | ESP32 TX (Arduino RX) |

## Quick start — production firmware

### 1. Flash Vest Main Controller (Arduino)

1. Open `Production/Vest Main Controller/Vest_Main_V5.ino` in Arduino IDE
2. Select board (Arduino Uno/Nano) and correct COM port
3. Upload sketch
4. Open Serial Monitor at **115200 baud** — expect v3 CSV lines:

```
MQ2r,MQ2p,MQ7r,MQ7p,MQ135r,MQ135p,MQ136r,MQ136p,TEMP,HUM,ALERT
```

### 2. Flash ESP32 MQTT Bridge

1. Copy `Production/Esp32 Mqtt Bridge/secrets.h.example` → `secrets.h`
2. Edit `secrets.h` with your Wi-Fi SSID, password, and MQTT broker IP
3. Open `Esp32_Mqtt_Bridge.ino`, select ESP32 board, upload
4. Verify MQTT publish:

```bash
mosquitto_sub -h <MQTT_BROKER> -t "mining/vest/#" -v
```

### 3. Expected MQTT payload

Topic: `mining/vest/vest-001/telemetry`

```json
{"d":"vest-001","t":3600,"m2r":363,"m2p":45.2,"m7r":289,"m7p":12.1,"135r":125,"135p":8.5,"136r":42,"136p":3.2,"tc":29.0,"h":65.0,"a":0}
```

## Running sensor tests

Flash one test sketch at a time to validate hardware before full integration.

### DHT22 test

```
Open:  Tests/DHT22 Test/DHT22_Test.ino
Pin:   A3
Expect: Temperature and humidity on serial monitor
```

### MQ sensors test

```
Open:  Tests/MQ Sensors Test/Sensor_Test.ino
Expect: Raw ADC values for MQ sensors on serial monitor
```

### MQ-136 test

```
Open:  Tests/MQ136 Test/MQ136_Test.ino
Pin:   A4
Expect: MQ-136 raw readings on serial monitor
```

## Serial output formats

| Format | Fields | Used by |
|--------|--------|---------|
| v3 (production) | 11 comma-separated: raw+ppm pairs + temp + hum + alert | Control room serial ingest |
| MQTT JSON | Compact keys (m2p, m7p, tc, h, a…) | Control room MQTT ingest |

Full format reference: [../Software/Documentation/Data Formats.md](../Software/Documentation/Data%20Formats.md)

## Alert thresholds (firmware PPM)

| Sensor | Warning |
|--------|---------|
| MQ-2 | 500 ppm |
| MQ-7 | 35 ppm |
| MQ-135 | 150 ppm |
| MQ-136 | 10 ppm |
| Temperature | 40 °C |
| Humidity | 90 % |

## SD card offline log

File created on vest SD: `VESTLOG.CSV`

```
uptime_s,mq2_raw,mq2_ppm,mq7_raw,mq7_ppm,mq135_raw,mq135_ppm,mq136_raw,mq136_ppm,temp_c,hum_pct,alert,synced
```

## Troubleshooting

| Issue | Check |
|-------|-------|
| No serial output | Baud 115200, correct COM port, vest powered |
| DHT22 reads -1 | Wiring on A3, 4.7k pull-up resistor |
| MQTT not publishing | `secrets.h` Wi-Fi/MQTT settings, broker reachable |
| SD not logging | CS pin D4, FAT-formatted card, wiring |

## Related documentation

- Software ingest: [../Software/README.md](../Software/README.md)
- Data formats: [../Software/Documentation/Data Formats.md](../Software/Documentation/Data%20Formats.md)
- Project overview: [../README.md](../README.md)
