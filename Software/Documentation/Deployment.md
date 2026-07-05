<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Deployment Guide

## Prerequisites

- Python 3.10+
- MQTT broker (Mosquitto recommended)
- Network access from control room PC to MQTT broker

## 1. Install dependencies

```bash
cd "/path/to/mineguard"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Configure environment

```bash
cp .env.example .env
nano .env
```

Minimum for field use:

```env
MQTT_ENABLED=true
MQTT_BROKER=192.168.1.50
FLASK_HOST=0.0.0.0
FLASK_PORT=8080
```

## 3. Run the control room

```bash
source .venv/bin/activate
python "Software/Run Control Room.py"
```

Open `http://<server-ip>:8080`.

## 4. Run as a background service (Linux systemd)

Create `/etc/systemd/system/mineguard.service`:

```ini
[Unit]
Description=MineGuard Control Room
After=network.target mosquitto.service

[Service]
Type=simple
User=deploy
WorkingDirectory=/path/to/mineguard
Environment=PATH=/path/to/mineguard/.venv/bin
ExecStart=/path/to/mineguard/.venv/bin/python "Software/Run Control Room.py"
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Logs: `Data/Runtime/mineguard.log`

## 5. Production checklist

- [ ] `.env` configured with correct `MQTT_BROKER`
- [ ] `FLASK_DEBUG=false`
- [ ] `LOG_LEVEL=INFO`
- [ ] Mosquitto running and reachable
- [ ] Vest ESP32 publishing to correct topic
- [ ] Dashboard shows live data at `:8080`
- [ ] `Data/Runtime/` directory writable

## 6. Troubleshooting

| Symptom | Check |
|---------|-------|
| Dashboard empty | MQTT broker running? `MQTT_BROKER` IP correct? Vest powered on? |
| MQTT offline badge | `mosquitto_sub -h <broker> -t "mining/vest/#" -v` |
| Serial offline | `SERIAL_ENABLED=true`, correct port, vest USB connected |
| No log file | Permissions on `Data/Runtime/` |
