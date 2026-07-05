<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# MineGuard

**Real-time health and environment monitoring for underground coal miners.**

MineGuard is a full-stack mining safety system: a sensor-equipped wearable vest, embedded firmware, MQTT telemetry, and a proprietary control room software suite with MSI scoring, predictive pre-alerts, fleet intelligence, and evacuation priority ranking.

---

## Project overview

```
MineGuard vest (sensors) → Arduino → ESP32 → MQTT → Control Room → Web dashboard
                              ↓
                          SD card backup
```

| Layer | Directory | Role |
|-------|-----------|------|
| Visual assets | [Assets/](Assets/Introduction.md) | Diagrams and uniform prototype photos |
| Reference data | [Data/](Data/Introduction.md) | Research datasets + runtime DB (local) |
| Embedded | [Firmware/](Firmware/Introduction.md) | Arduino + ESP32 production firmware |
| Control room | [Software/](Software/Introduction.md) | MineGuard Software Suite + dashboard |

---

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set MQTT_BROKER
python "Software/Run Control Room.py"
```

Open **http://localhost:8080**

Full software setup: **[Software/README.md](Software/README.md)**

---

## Directory guide

Each main folder has an **Introduction** (what and why) and a **README** (structure, prerequisites, how to run):

| Folder | Introduction | Technical README |
|--------|--------------|------------------|
| **Assets** | [Assets/Introduction.md](Assets/Introduction.md) | [Assets/README.md](Assets/README.md) |
| **Data** | [Data/Introduction.md](Data/Introduction.md) | [Data/README.md](Data/README.md) |
| **Firmware** | [Firmware/Introduction.md](Firmware/Introduction.md) | [Firmware/README.md](Firmware/README.md) |
| **Software** | [Software/Introduction.md](Software/Introduction.md) | [Software/README.md](Software/README.md) |

---

## MineGuard Software Suite

| Feature | Description |
|---------|-------------|
| **MSI (Safety Index)** | Composite 0–100 score from all sensors |
| **MineGuard Pulse** | Pre-alert on rising gas trends before buzzer fires |
| **Fleet intelligence** | Fleet MSI, tier counts, highest-risk ranking |
| **Evacuation priority** | Ranked urgency with supervisor action recommendations |
| **Zone inference** | Cross-vest localized hazard detection |
| **Personal baselines** | Per-miner MSI deviation tracking |
| **Offline reconciliation** | Gap detection and delayed-ingest tagging |
| **Shift Safety Report** | Auto-generated operational report (JSON) |

Details: [Software/Documentation/Software Suite.md](Software/Documentation/Software%20Suite.md)

---

## Hardware sensors

| Sensor | Pin | Measures |
|--------|-----|----------|
| MQ-135 | A0 | Ammonia / CO₂ |
| MQ-2 | A1 | Methane / Smoke |
| MQ-7 | A2 | Carbon Monoxide |
| MQ-136 | A4 | Hydrogen sulphide |
| DHT22 | A3 | Temperature / Humidity |

Pin map and flash guide: [Firmware/README.md](Firmware/README.md)

---

## Repository layout

```
├── README.md                 ← This file (master overview)
├── requirements.txt
├── .env.example
├── Assets/                   ← Diagrams + uniform photos
├── Data/                     ← Research datasets + Runtime (local)
├── Firmware/                 ← Arduino + ESP32 sketches
└── Software/                 ← MineGuard Control Room application
```

**Not in Git** (gitignored): `Docs/`, `Data/Runtime/`, `.venv/`, `.env`, `**/secrets.h`

---

## Copyright

© **Rohith Kumar Vasista**, 2026. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
