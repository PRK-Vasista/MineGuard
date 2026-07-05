<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# REST API Reference

Base URL: `http://<host>:<port>` (default `http://localhost:8080`)

All responses are JSON. Timestamps are ISO 8601 UTC.

---

## GET /api/health

System health and connection status.

**Response 200**

```json
{
  "status": "ok",
  "timestamp": "2026-07-05T16:30:00+00:00",
  "mqtt_enabled": true,
  "mqtt_connected": true,
  "serial_enabled": false,
  "serial_connected": null
}
```

---

## GET /api/stats

Aggregate statistics.

**Response 200**

```json
{
  "total_readings": 1523,
  "total_alerts": 7,
  "active_devices": 2,
  "last_reading_at": "2026-07-05T16:29:58.123456+00:00"
}
```

---

## GET /api/devices

Latest reading per device (same as `/api/readings/latest`).

**Response 200** — array of reading objects.

---

## GET /api/readings/latest

Latest reading for each known device.

**Response 200**

```json
[
  {
    "id": 1523,
    "device_id": "vest-001",
    "source": "mqtt",
    "recorded_at": "2026-07-05T16:29:58+00:00",
    "uptime_s": 3600,
    "mq2_raw": 363,
    "mq2_ppm": 45.2,
    "mq7_raw": 289,
    "mq7_ppm": 12.1,
    "mq135_raw": 125,
    "mq135_ppm": 8.5,
    "mq136_raw": 42,
    "mq136_ppm": 3.2,
    "temp_c": 29.0,
    "hum_pct": 65.0,
    "alert": false,
    "format_version": "mqtt"
  }
]
```

---

## GET /api/readings/history

Historical readings (newest first).

**Query parameters**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `device_id` | string | *(all)* | Filter by device |
| `limit` | int | 100 | Max rows (1–1000) |

**Example**

```
GET /api/readings/history?device_id=vest-001&limit=50
```

---

## GET /api/alerts

Recent alert events.

**Query parameters**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 50 | Max rows (1–500) |

**Response 200**

```json
[
  {
    "id": 7,
    "device_id": "vest-001",
    "recorded_at": "2026-07-05T16:25:00+00:00",
    "message": "MQ2 high (520.0 ppm); CO high (40.0 ppm)",
    "mq2_ppm": 520.0,
    "mq7_ppm": 40.0,
    "mq135_ppm": 8.5,
    "mq136_ppm": 3.2,
    "temp_c": 29.0,
    "hum_pct": 65.0
  }
]
```

---

## GET /api/safety/fleet

MineGuard fleet intelligence — aggregate MSI and per-vest safety snapshots.

**Response 200**

```json
{
  "fleet": {
    "fleet_msi": 72.5,
    "active_vests": 3,
    "tier_counts": { "SAFE": 1, "WATCH": 1, "WARNING": 1, "CRITICAL": 0, "EMERGENCY": 0 },
    "pre_alert_count": 1,
    "highest_risk_device": "vest-002",
    "highest_risk_msi": 45.2,
    "highest_risk_tier": "WARNING"
  },
  "vests": [ ... ]
}
```

---

## GET /api/safety/device/{device_id}

Live MSI assessment and MSI history for one vest.

**Response 200**

```json
{
  "assessment": { "msi": 72.5, "risk_tier": "WATCH", "pre_alert": 0, ... },
  "history": [ ... ]
}
```

**Response 404** — device not found.

---

## GET /api/incidents

MineGuard auto-logged incident timeline (pre-alerts, tier escalations, firmware alerts).

**Query parameters**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 50 | Max rows (1–500) |

---

## Error responses

| Code | Body |
|------|------|
| 404 | `{"error": "Not found"}` |
| 500 | `{"error": "Internal server error"}` |
