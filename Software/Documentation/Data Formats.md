<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Data Formats

Telemetry formats accepted by MineGuard. These match current vest firmware outputs.

---

## MQTT JSON (ESP32 — primary)

**Topic:** `mining/vest/{device_id}/telemetry`  
**Example topic:** `mining/vest/vest-001/telemetry`

**Payload:**

```json
{
  "d": "vest-001",
  "t": 3600,
  "m2r": 363,
  "m2p": 45.2,
  "m7r": 289,
  "m7p": 12.1,
  "135r": 125,
  "135p": 8.5,
  "136r": 42,
  "136p": 3.2,
  "tc": 29.0,
  "h": 65.0,
  "a": 0
}
```

| Field | Meaning |
|-------|---------|
| `d` | Device ID |
| `t` | Uptime (seconds since Arduino boot) |
| `m2r` / `m2p` | MQ-2 raw ADC / PPM |
| `m7r` / `m7p` | MQ-7 raw ADC / PPM |
| `135r` / `135p` | MQ-135 raw ADC / PPM |
| `136r` / `136p` | MQ-136 raw ADC / PPM |
| `tc` | Temperature °C (-1 if sensor error) |
| `h` | Humidity % (-1 if sensor error) |
| `a` | Alert flag (0 or 1) |

---

## Serial v3 (USB — production firmware)

Comma-separated, **11 fields**:

```
MQ2r,MQ2p,MQ7r,MQ7p,MQ135r,MQ135p,MQ136r,MQ136p,TEMP,HUM,ALERT
```

**Example:**

```
363,45.2,289,12.1,125,8.5,42,3.2,29.0,65.0,0
```

Lines starting with `#` are ignored (firmware debug/comments).

---

## Serial v2 and v1 (legacy)

v2: 7 comma-separated raw fields. v1: 5 space-separated fields. Both are auto-detected by `Core/parser.py`.

---

## SD card CSV (offline log)

File: `VESTLOG.CSV` on vest SD card.

```
uptime_s,mq2_raw,mq2_ppm,mq7_raw,mq7_ppm,mq135_raw,mq135_ppm,mq136_raw,mq136_ppm,temp_c,hum_pct,alert,synced
```

---

## Default alert thresholds (firmware PPM)

| Sensor | Warning PPM |
|--------|-------------|
| MQ-2 (methane proxy) | 500 |
| MQ-7 (CO) | 35 |
| MQ-135 (air quality) | 150 |
| MQ-136 (H₂S) | 10 |
| Temperature | 40 °C |
| Humidity | 90 % |

PPM values are indicative — not lab-grade calibration.
