<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Module Reference

Public methods in MineGuard Control Room include **Purpose**, **Inputs**, **Outputs**, and **Raises** in their docstrings. This document is a quick index.

## Config/settings.py

| Function / Method | Purpose |
|-------------------|---------|
| `_env_bool()` | Parse boolean environment variable |
| `Settings.ensure_directories()` | Create log and database parent directories |

## Core/models.py — VestReading

| Method | Purpose |
|--------|---------|
| `to_dict()` | Serialize for JSON API |
| `from_parsed_serial()` | Build from serial parser output |
| `from_mqtt()` | Build from MQTT JSON payload |

## Core/parser.py

| Function | Purpose |
|----------|---------|
| `parse_serial_line()` | Parse v1/v2/v3 serial line → dict or None |
| `parse_mqtt_message()` | Parse MQTT topic + payload → VestReading or None |

## Core/database.py — Database

| Method | Purpose |
|--------|---------|
| `insert_reading()` | Persist reading; log alert if threshold breached |
| `get_latest_by_device()` | Latest reading per device |
| `get_history()` | Historical readings with optional filter |
| `get_alerts()` | Recent alert events |
| `get_stats()` | Aggregate counters for dashboard |

## Services/reading_hub.py — ReadingHub

| Method | Purpose |
|--------|---------|
| `subscribe()` | Register post-ingest callback |
| `publish()` | Store reading and notify subscribers |

## Services/mqtt_ingest.py — MqttIngestService

| Method | Purpose |
|--------|---------|
| `is_connected` | MQTT broker connection state |
| `start()` | Start background ingest thread |
| `stop()` | Stop thread and disconnect |

## Services/serial_ingest.py — SerialIngestService

| Method | Purpose |
|--------|---------|
| `is_connected` | Serial port open state |
| `start()` | Start background ingest thread |
| `stop()` | Stop thread |

## Services/safety_processor.py — SafetyProcessor

| Method | Purpose |
|--------|---------|
| `__call__()` | Run MSI assessment, store snapshot, and log incidents per reading |

## Services/intelligence_processor.py — IntelligenceProcessor

| Method | Purpose |
|--------|---------|
| `process()` | Update baselines, detect sync gaps, and infer zone events |

## Utils/logging_setup.py

| Function | Purpose |
|----------|---------|
| `setup_logging()` | Configure rotating file + console handlers |

## Web/app_factory.py

| Function | Purpose |
|----------|---------|
| `create_app()` | Build Flask app with REST routes |
| `start_background_services()` | Start ingest threads and safety processing |
| `stop_background_services()` | Graceful shutdown |

## main.py

| Function | Purpose |
|--------|---------|
| `main()` | Bootstrap logging, services, and Flask server |

For full parameter and return details, read the docstrings in each source file.
