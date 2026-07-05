<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Software — Technical Guide

## Folder structure

```
Software/
├── Introduction.md
├── README.md                          ← This file
├── Run Control Room.py                ← Application entry point
├── MineGuard Control Room/            ← Production package
│   ├── Config/                        ← Environment settings (.env)
│   ├── Core/                          ← Models, parser, DB, safety & intelligence engines
│   ├── Services/                      ← MQTT, serial, safety & intelligence processors
│   ├── Web/                           ← Flask app, dashboard, REST API
│   │   ├── Templates/dashboard.html
│   │   └── Static/                    ← CSS + JS
│   ├── Utils/                         ← Logging setup
│   └── main.py                        ← Bootstrap
└── Documentation/
    ├── Architecture.md
    ├── Configuration.md
    ├── Api Reference.md
    ├── Data Formats.md
    ├── Deployment.md
    ├── Module Reference.md
    └── Software Suite.md
```

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.10+ |
| pip | Latest |
| MQTT broker | Mosquitto (for field MQTT mode) |
| OS | Linux / Windows / macOS |

## Quick start

From the **project root**:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set MQTT_BROKER to your broker IP
python "Software/Run Control Room.py"
```

Open **http://localhost:8080** for the control room dashboard.

## Configuration

Copy and edit `.env` in the project root:

```env
MQTT_ENABLED=true
MQTT_BROKER=192.168.1.100
SERIAL_ENABLED=false
FLASK_PORT=8080
DATABASE_PATH=Data/Runtime/mineguard.db
LOG_FILE=Data/Runtime/mineguard.log
```

Full reference: [Documentation/Configuration.md](Documentation/Configuration.md)

## Running modes

### Mode A — MQTT only (field deployment)

```env
MQTT_ENABLED=true
SERIAL_ENABLED=false
```

Vest → ESP32 → Mosquitto → this software.

### Mode B — USB serial (lab bench)

```env
MQTT_ENABLED=false
SERIAL_ENABLED=true
SERIAL_PORT=/dev/ttyUSB0        # Windows: COM4
SERIAL_BAUDRATE=115200
```

### Mode C — Both (development)

Enable both `MQTT_ENABLED` and `SERIAL_ENABLED`.

## REST API — key endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | System and connection status |
| `GET /api/safety/fleet` | Fleet MSI and per-vest safety |
| `GET /api/intelligence/evacuation` | Evacuation priority ranking |
| `GET /api/intelligence/zones` | Cross-vest zone events |
| `GET /api/incidents` | Incident audit timeline |
| `GET /api/reports/shift?hours=8` | Shift Safety Report (JSON) |

Full API reference: [Documentation/Api Reference.md](Documentation/Api%20Reference.md)

## Testing / verification

### Smoke test (no hardware)

```bash
source .venv/bin/activate
python -c "
import sys; from pathlib import Path
sys.path.insert(0, str(Path('Software/MineGuard Control Room').resolve()))
from Web.app_factory import create_app
app = create_app()
with app.test_client() as c:
    assert c.get('/api/health').status_code == 200
print('OK')
"
```

### With live MQTT

```bash
mosquitto_sub -h localhost -t "mining/vest/#" -v   # terminal 1
python "Software/Run Control Room.py"               # terminal 2
```

### Dashboard features to verify

- Fleet MSI bar and tier counts
- Per-vest MSI gauge and risk tier badge
- Evacuation priority panel
- Zone events panel
- Shift report download (JSON button)

## Package modules

| Module | Responsibility |
|--------|----------------|
| `Core/safety_engine.py` | MSI, tiers, MineGuard Pulse |
| `Core/intelligence_engine.py` | Baselines, zones, evacuation |
| `Core/shift_report.py` | Shift Safety Report generator |
| `Services/safety_processor.py` | Per-reading safety pipeline |
| `Services/intelligence_processor.py` | Baselines, gaps, zone detection |
| `Web/app_factory.py` | Flask routes and service lifecycle |

Method-level docs: [Documentation/Module Reference.md](Documentation/Module%20Reference.md)

## Production deployment

See [Documentation/Deployment.md](Documentation/Deployment.md) for systemd service setup and production checklist.

## Related documentation

- Software Suite algorithms: [Documentation/Software Suite.md](Documentation/Software%20Suite.md)
- Firmware (data source): [../Firmware/README.md](../Firmware/README.md)
- Project overview: [../README.md](../README.md)
