<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# MineGuard Software Suite

Proprietary in-house software layer for the MineGuard wearable mining safety system. These features differentiate MineGuard from generic MQTT dashboards and sensor loggers.

## Suite components

| Component | Module | Description |
|-----------|--------|-------------|
| **MineGuard Safety Index (MSI)** | `Core/safety_engine.py` | Composite 0–100 safety score from all sensors |
| **Five-tier risk classification** | `Core/safety_engine.py` | SAFE → WATCH → WARNING → CRITICAL → EMERGENCY |
| **MineGuard Pulse** | `Core/safety_engine.py` | Predictive pre-alert before firmware threshold breach |
| **Environmental coupling model** | `Core/safety_engine.py` | Heat + humidity amplification of gas risk |
| **Fleet intelligence** | `Core/safety_engine.py` | Fleet MSI, tier counts, highest-risk vest ranking |
| **Incident auto-logging** | `Services/safety_processor.py` | Audit trail for escalations and pre-alerts |
| **Control Room dashboard** | `Web/` | MSI gauges, fleet bar, incident timeline |

---

## MineGuard Safety Index (MSI)

**Purpose:** Single actionable score per vest (0 = worst, 100 = safest).

**Algorithm:**

1. Each sensor channel is normalized to a **risk ratio** (0.0–1.5) against its warning threshold.
2. Channels are combined using **mining-specific weights**:
   - MQ-2 (methane): 30%
   - MQ-7 (CO): 25%
   - MQ-136 (H₂S): 20%
   - MQ-135 (air quality): 10%
   - Temperature: 8%
   - Humidity: 7%
3. **Environmental coupling:** When temperature ≥ 32 °C AND humidity ≥ 80%, gas risk is multiplied by 1.15 (underground heat-stress amplification).
4. **MSI = 100 − (composite_risk × 100)**

This runs in software on every ingested reading — no firmware change required.

---

## Five-tier risk classification

| Tier | MSI range | Trigger conditions |
|------|-----------|-------------------|
| **SAFE** | 80–100 | All sensors within normal range |
| **WATCH** | 60–79 | Elevated but below warning |
| **WARNING** | 40–59 | High composite risk OR MineGuard Pulse pre-alert |
| **CRITICAL** | 20–39 | Firmware alert OR multiple sensors ≥ 70% threshold |
| **EMERGENCY** | 0–19 | Any sensor at/above 100% threshold |

---

## MineGuard Pulse (pre-alert)

**Purpose:** Early warning before the vest buzzer fires.

Detects **rising trends** on MQ-2, MQ-7, or MQ-136 when:
- Value is already ≥ 40% of threshold
- Trend is rising over the last 4–8 samples
- Rise rate ≥ 12% since oldest sample in window

Pre-alerts appear on the dashboard and are logged as `PRE_ALERT` incidents.

---

## Fleet intelligence

The control room aggregates per-vest MSI into:
- **Fleet MSI** — average across active vests
- **Tier counts** — how many vests in each risk tier
- **Highest-risk device** — lowest MSI vest ranked first
- **Pre-alert count** — vests with active MineGuard Pulse warnings

API: `GET /api/safety/fleet`

---

## Incident auto-logging

Every significant event is stored in the `incidents` table:

| Type | When logged |
|------|-------------|
| `PRE_ALERT` | MineGuard Pulse trend warning |
| `TIER_ESCALATION` | Risk tier worsens (e.g. WATCH → WARNING) |
| `FIRMWARE_ALERT` | Vest hardware alert flag set |

API: `GET /api/incidents`

---

## API reference (suite endpoints)

### GET /api/safety/fleet

Fleet summary + latest safety snapshot per vest.

### GET /api/safety/device/{device_id}

Live MSI assessment + 30-point MSI history.

### GET /api/incidents?limit=50

Auto-logged incident timeline with full assessment snapshots.

---

## Novelty summary

Unlike off-the-shelf IoT dashboards, MineGuard Software Suite provides:

1. **Domain-weighted composite scoring** tuned for underground mining gas profiles
2. **Software-side predictive pre-alerts** independent of fixed firmware thresholds
3. **Environmental stress coupling** between heat, humidity, and gas risk
4. **Fleet-level situational awareness** for control room supervisors
5. **Automated incident audit trail** with tier escalation tracking

These capabilities are implemented entirely in the MineGuard Control Room software and apply to all vests without firmware updates.

---

## Advanced intelligence (Suite v2)

| Component | Module | Description |
|-----------|--------|-------------|
| **Evacuation Priority Engine** | `Core/intelligence_engine.py` | Ranks vests by urgency with recommended supervisor actions |
| **Personal MSI Baseline** | `Core/intelligence_engine.py` | Per-miner EMA baseline and deviation scoring |
| **Cross-vest Zone Inference** | `Core/intelligence_engine.py` | Detects localized methane/CO/H₂S when multiple vests spike together |
| **Offline Sync Reconciliation** | `Services/intelligence_processor.py` | Tags delayed ingest, logs telemetry gaps, flags post-sync anomalies |
| **Shift Safety Report** | `Core/shift_report.py` | Auto-generated operational report with recommendations |

### Evacuation priority formula

Priority score (0–100, higher = evacuate first) combines:
- Inverse MSI (32%)
- Risk tier weight (up to 85 pts scaled)
- MineGuard Pulse pre-alert (+18)
- Rising gas trends (+14)
- Personal baseline deviation (22%)
- Firmware alert (+12)

Recommended actions: `IMMEDIATE EVACUATION` → `EVACUATE` → `WARN` → `WATCH` → `MONITOR`

### Zone inference

When **≥2 vests** show **rising** MQ-2, MQ-7, or MQ-136 above **50% of threshold** concurrently, a zone event is logged (`ZONE_METHANE`, `ZONE_CO`, `ZONE_H2S`, or `ZONE_MULTI_GAS`).

### Personal baseline

Exponential moving average (α=0.08) tracks each miner's normal MSI and gas levels. After 5+ samples, deviation from baseline contributes to evacuation ranking and post-sync anomaly detection.

### Offline reconciliation

Readings with **>3 min lag** or **>2 min gap** from prior sample are tagged `offline_delayed`. Gaps are logged in `sync_gaps` and surfaced in shift reports.

### Shift Safety Report

`GET /api/reports/shift?hours=8` — JSON report with fleet summary, per-device MSI stats, incidents, zone events, sync gaps, and supervisor recommendations. Downloadable from the control room dashboard.

### New API endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /api/intelligence/evacuation` | Ranked evacuation priority list |
| `GET /api/intelligence/zones` | Cross-vest zone events |
| `GET /api/intelligence/baselines` | Personal MSI baselines |
| `GET /api/intelligence/sync-gaps` | Offline gap reconciliation log |
| `GET /api/reports/shift` | Shift Safety Report |
