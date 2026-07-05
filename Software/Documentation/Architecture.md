<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Architecture

## Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     WEARABLE VEST (firmware)                     │
│  Sensors → Arduino → [SD backup] → ESP32 → Wi-Fi → MQTT         │
└───────────────────────────────┬─────────────────────────────────┘
                                │ MQTT JSON
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│              MineGuard Control Room (Software/)                  │
│  ┌─────────────┐   ┌──────────────┐   ┌─────────────────────┐  │
│  │ MQTT Ingest │──►│ Reading Hub  │──►│ SQLite Database     │  │
│  └─────────────┘   │              │   └──────────┬──────────┘  │
│  ┌─────────────┐   │  publish()   │              │             │
│  │Serial Ingest│──►│              │              │             │
│  └─────────────┘   └──────────────┘              │             │
│                                │                  ▼             │
│                         ┌──────▼──────┐   ┌─────────────────┐   │
│                         │ Flask API   │◄──│ Web Dashboard   │   │
│                         └─────────────┘   └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Package layout

```
Software/MineGuard Control Room/
├── Config/          settings.py — environment configuration
├── Core/            models, parser, database, exceptions
├── Services/        MQTT/serial ingest, hub, safety processing
├── Web/             Flask app, Templates, Static assets
├── Utils/           logging_setup
└── main.py          Application bootstrap
```

## Modules

| Module | Responsibility |
|--------|----------------|
| `Config/settings.py` | Load settings from `.env` |
| `Core/models.py` | Normalized `VestReading` dataclass |
| `Core/parser.py` | Parse serial v1/v2/v3 and MQTT JSON |
| `Core/database.py` | SQLite schema, insert, queries |
| `Core/exceptions.py` | `DatabaseError`, `ParseError` |
| `Utils/logging_setup.py` | Rotating file + console logging |
| `Services/reading_hub.py` | Central publish bus |
| `Services/mqtt_ingest.py` | Background MQTT subscriber |
| `Services/serial_ingest.py` | Background serial reader with reconnect |
| `Services/safety_processor.py` | MSI assessment, snapshots, and incident logging |
| `Services/intelligence_processor.py` | Baselines, sync gaps, and zone inference |
| `Core/safety_engine.py` | MSI scoring, tiers, MineGuard Pulse |
| `Core/intelligence_engine.py` | Evacuation priority and zone detection algorithms |
| `Web/app_factory.py` | Flask routes, service lifecycle |

## Data flow

1. **Ingest** — MQTT or serial thread receives raw data
2. **Parse** — Convert to `VestReading` (normalized PPM, temp, alert)
3. **Store** — Insert into `readings` table; if alert, also `alert_events`
4. **Analyze** — Safety engine and intelligence processor update snapshots and incidents
5. **Serve** — Dashboard polls `/api/*` every 2 seconds

## Error handling

- Ingest failures are **logged**, never crash the app
- Serial/MQTT services **auto-reconnect** with backoff
- Database errors propagate from `hub.publish()` and are logged per message

## Threading model

- Main thread: Flask HTTP server
- Daemon thread: MQTT client loop
- Daemon thread: Serial read loop (if enabled)

All database access is protected by a threading lock.

## Method documentation

Every public function and method includes docstrings with **Purpose**, **Inputs**, **Outputs**, and **Raises** (where applicable). See [Module Reference.md](Module Reference.md).
