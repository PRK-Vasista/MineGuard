<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Configuration

All settings are loaded from `.env` in the project root. Copy `.env.example` to get started.

## Logging

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `LOG_FILE` | `Data/Runtime/mineguard.log` | Rotating log file path |

## Database

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_PATH` | `Data/Runtime/mineguard.db` | SQLite database file |

## MQTT ingest

| Variable | Default | Description |
|----------|---------|-------------|
| `MQTT_ENABLED` | `true` | Enable MQTT subscriber |
| `MQTT_BROKER` | `localhost` | Broker hostname or IP |
| `MQTT_PORT` | `1883` | Broker port |
| `MQTT_TOPIC` | `mining/vest/+/telemetry` | Subscribe pattern (`+` = device ID) |
| `MQTT_USER` | *(empty)* | Optional username |
| `MQTT_PASSWORD` | *(empty)* | Optional password |

## Serial ingest (USB legacy)

| Variable | Default | Description |
|----------|---------|-------------|
| `SERIAL_ENABLED` | `false` | Enable USB serial reader |
| `SERIAL_PORT` | `COM4` | Port (`/dev/ttyUSB0` on Linux) |
| `SERIAL_BAUDRATE` | `115200` | Must match Arduino firmware |
| `SERIAL_DEVICE_ID` | `vest-usb` | Device ID assigned to serial readings |

## Web UI

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_HOST` | `0.0.0.0` | Bind address (`0.0.0.0` = all interfaces) |
| `FLASK_PORT` | `8080` | HTTP port |
| `FLASK_DEBUG` | `false` | Flask debug mode (do not use in production) |

## Example configurations

### Field deployment (MQTT only)

```env
MQTT_ENABLED=true
MQTT_BROKER=192.168.1.50
SERIAL_ENABLED=false
FLASK_HOST=0.0.0.0
FLASK_PORT=8080
```

### Lab bench (USB serial)

```env
MQTT_ENABLED=false
SERIAL_ENABLED=true
SERIAL_PORT=/dev/ttyUSB0
SERIAL_DEVICE_ID=vest-lab-01
```
