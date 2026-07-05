"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard advanced intelligence — baselines, zones, evacuation, offline analysis.
"""

from datetime import datetime, timezone

from Core.intelligence_models import (
    DeviceBaseline,
    EvacuationPriority,
    IngestMode,
    SyncGapRecord,
    ZoneEvent,
    ZoneEventType,
    ZoneSeverity,
)
from Core.models import VestReading
from Core.safety_models import RiskTier, SafetyAssessment, TrendDirection

# EMA smoothing for personal baselines (lower = slower adaptation)
BASELINE_ALPHA = 0.08
BASELINE_MIN_SAMPLES = 5

# Offline detection thresholds
OFFLINE_LAG_SECONDS = 180.0
OFFLINE_GAP_SECONDS = 120.0

# Cross-vest zone inference
ZONE_MIN_VESTS = 2
ZONE_MIN_SENSOR_FRACTION = 0.50
ZONE_DEBOUNCE_SECONDS = 600

TIER_RANK = {
    RiskTier.SAFE: 0,
    RiskTier.WATCH: 1,
    RiskTier.WARNING: 2,
    RiskTier.CRITICAL: 3,
    RiskTier.EMERGENCY: 4,
}

TIER_EVAC_SCORE = {
    RiskTier.SAFE: 0.0,
    RiskTier.WATCH: 12.0,
    RiskTier.WARNING: 28.0,
    RiskTier.CRITICAL: 55.0,
    RiskTier.EMERGENCY: 85.0,
}


def update_baseline(
    current: DeviceBaseline | None,
    reading: VestReading,
    msi: float,
    updated_at: str,
) -> DeviceBaseline:
    """
    Purpose: Update personal baseline using exponential moving average.

    Inputs:
        current: Existing baseline or None for first sample.
        reading: Latest vest telemetry.
        msi: Current MineGuard Safety Index.
        updated_at: ISO timestamp.

    Outputs:
        Updated DeviceBaseline profile.
    """
    if current is None or current.sample_count < 1:
        return DeviceBaseline(
            device_id=reading.device_id,
            baseline_msi=msi,
            msi_variance=0.0,
            mq2_baseline=max(reading.mq2_ppm, 0),
            mq7_baseline=max(reading.mq7_ppm, 0),
            mq136_baseline=max(reading.mq136_ppm, 0),
            sample_count=1,
            updated_at=updated_at,
        )

    alpha = BASELINE_ALPHA
    new_msi = current.baseline_msi * (1 - alpha) + msi * alpha
    delta = msi - new_msi
    new_var = current.msi_variance * (1 - alpha) + (delta ** 2) * alpha

    return DeviceBaseline(
        device_id=reading.device_id,
        baseline_msi=new_msi,
        msi_variance=new_var,
        mq2_baseline=current.mq2_baseline * (1 - alpha) + max(reading.mq2_ppm, 0) * alpha,
        mq7_baseline=current.mq7_baseline * (1 - alpha) + max(reading.mq7_ppm, 0) * alpha,
        mq136_baseline=current.mq136_baseline * (1 - alpha) + max(reading.mq136_ppm, 0) * alpha,
        sample_count=current.sample_count + 1,
        updated_at=updated_at,
    )


def compute_baseline_deviation(msi: float, baseline: DeviceBaseline | None) -> float:
    """
    Purpose: Measure how far current MSI deviates from personal baseline.

    Inputs:
        msi: Current MineGuard Safety Index.
        baseline: Device baseline profile.

    Outputs:
        Deviation score 0–100 (higher = more abnormal for this miner).
    """
    if baseline is None or baseline.sample_count < BASELINE_MIN_SAMPLES:
        return 0.0

    spread = max(baseline.msi_variance ** 0.5, 8.0)
    z = abs(msi - baseline.baseline_msi) / spread
    return min(100.0, z * 18.0)


def classify_ingest_mode(
    reading: VestReading,
    last_recorded_at: str | None,
    now: datetime | None = None,
) -> tuple[IngestMode, float, SyncGapRecord | None]:
    """
    Purpose: Detect live vs offline-delayed ingest and telemetry gaps.

    Inputs:
        reading: Incoming vest reading.
        last_recorded_at: ISO timestamp of prior reading for this device.
        now: Reference time (defaults to UTC now).

    Outputs:
        Tuple of (ingest mode, lag seconds, optional SyncGapRecord).
    """
    now = now or datetime.now(timezone.utc)
    ts = reading.recorded_at
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)

    lag_s = max(0.0, (now - ts).total_seconds())
    gap_record = None

    if last_recorded_at:
        try:
            last_ts = datetime.fromisoformat(last_recorded_at)
            if last_ts.tzinfo is None:
                last_ts = last_ts.replace(tzinfo=timezone.utc)
            gap_s = max(0.0, (ts - last_ts).total_seconds())
            if gap_s > OFFLINE_GAP_SECONDS:
                gap_record = SyncGapRecord(
                    device_id=reading.device_id,
                    gap_start=last_recorded_at,
                    gap_end=ts.isoformat(),
                    gap_seconds=gap_s,
                    ingest_mode=IngestMode.OFFLINE_DELAYED.value,
                    resolved_by_reading_id=0,
                )
        except ValueError:
            pass

    if lag_s > OFFLINE_LAG_SECONDS:
        return IngestMode.OFFLINE_DELAYED, lag_s, gap_record
    if gap_record is not None:
        return IngestMode.OFFLINE_DELAYED, lag_s, gap_record
    return IngestMode.LIVE, lag_s, gap_record


def compute_evacuation_priorities(
    snapshots: list[dict],
    baselines: dict[str, DeviceBaseline],
    readings: dict[str, dict],
) -> list[EvacuationPriority]:
    """
    Purpose: Rank vests by evacuation urgency for control room response.

    Inputs:
        snapshots: Latest safety snapshot dicts per device.
        baselines: Device ID to baseline profile map.
        readings: Device ID to latest reading dict map.

    Outputs:
        Sorted list of EvacuationPriority (highest urgency first).
    """
    priorities: list[EvacuationPriority] = []

    for snap in snapshots:
        device = snap["device_id"]
        msi = float(snap["msi"])
        tier = snap["risk_tier"]
        pre_alert = bool(snap.get("pre_alert", 0))
        baseline = baselines.get(device)
        deviation = compute_baseline_deviation(msi, baseline)

        try:
            risk_tier = RiskTier(tier)
        except ValueError:
            risk_tier = RiskTier.SAFE

        mq2_trend = snap.get("mq2_trend", "stable")
        mq7_trend = snap.get("mq7_trend", "stable")
        reading = readings.get(device, {})
        firmware_alert = bool(reading.get("alert", 0))

        trend_boost = 0.0
        if mq2_trend == TrendDirection.RISING.value or mq7_trend == TrendDirection.RISING.value:
            trend_boost = 14.0

        factors = {
            "msi_inverse": (100.0 - msi) * 0.32,
            "tier": TIER_EVAC_SCORE.get(risk_tier, 0.0),
            "pre_alert": 18.0 if pre_alert else 0.0,
            "trend": trend_boost,
            "baseline_deviation": deviation * 0.22,
            "firmware_alert": 12.0 if firmware_alert else 0.0,
        }
        score = min(100.0, sum(factors.values()))
        action = _evacuation_action(risk_tier, pre_alert, score)

        priorities.append(
            EvacuationPriority(
                device_id=device,
                priority_score=score,
                rank=0,
                msi=msi,
                risk_tier=tier,
                pre_alert=pre_alert,
                baseline_deviation=deviation,
                action=action,
                factors=factors,
            )
        )

    priorities.sort(key=lambda p: p.priority_score, reverse=True)
    for idx, item in enumerate(priorities, start=1):
        item.rank = idx
    return priorities


def detect_zone_events(
    snapshots: list[dict],
    recent_zone_times: dict[str, str],
    detected_at: str | None = None,
) -> list[ZoneEvent]:
    """
    Purpose: Infer localized zone hazards when multiple vests spike together.

    Inputs:
        snapshots: Latest safety snapshots for all active vests.
        recent_zone_times: Last event time per event_type for debouncing.
        detected_at: ISO timestamp for event (defaults to now UTC).

    Outputs:
        List of new ZoneEvent objects (empty if none detected).
    """
    detected_at = detected_at or datetime.now(timezone.utc).isoformat()
    events: list[ZoneEvent] = []

    methane_vests = _vests_with_rising_gas(snapshots, "mq2", "mq2_trend")
    co_vests = _vests_with_rising_gas(snapshots, "mq7", "mq7_trend")
    h2s_vests = _vests_with_rising_gas(snapshots, "mq136", "mq136_trend")

    candidates = [
        (ZoneEventType.ZONE_METHANE, methane_vests, "methane"),
        (ZoneEventType.ZONE_CO, co_vests, "carbon monoxide"),
        (ZoneEventType.ZONE_H2S, h2s_vests, "hydrogen sulphide"),
    ]

    for event_type, devices, label in candidates:
        if len(devices) < ZONE_MIN_VESTS:
            continue
        if _recently_logged(event_type.value, recent_zone_times, detected_at):
            continue

        severity = _zone_severity(devices, snapshots)
        zone_id = f"zone-{event_type.value.lower()}-{detected_at[:16].replace(':', '')}"
        summary = (
            f"Localized {label} event — {len(devices)} vests showing concurrent rising "
            f"readings: {', '.join(devices)}"
        )
        events.append(
            ZoneEvent(
                zone_id=zone_id,
                event_type=event_type,
                severity=severity,
                affected_devices=devices,
                summary=summary,
                detected_at=detected_at,
                metrics={"vest_count": len(devices), "gas": label},
            )
        )

    all_spike = set(methane_vests) & set(co_vests)
    if len(all_spike) >= ZONE_MIN_VESTS and not _recently_logged(
        ZoneEventType.ZONE_MULTI_GAS.value, recent_zone_times, detected_at
    ):
        devices = sorted(all_spike)
        events.append(
            ZoneEvent(
                zone_id=f"zone-multi-{detected_at[:16].replace(':', '')}",
                event_type=ZoneEventType.ZONE_MULTI_GAS,
                severity=ZoneSeverity.CRITICAL,
                affected_devices=devices,
                summary=f"Multi-gas zone event — {len(devices)} vests: {', '.join(devices)}",
                detected_at=detected_at,
                metrics={"vest_count": len(devices), "gases": ["methane", "co"]},
            )
        )

    return events


def _vests_with_rising_gas(snapshots: list[dict], risk_key: str, trend_key: str) -> list[str]:
    """
    Purpose: Filter vests with rising trend and elevated sensor risk.

    Inputs:
        snapshots: Safety snapshot dicts.
        risk_key: Key in sensor_risks dict (mq2, mq7, mq136).
        trend_key: Trend field name on snapshot.

    Outputs:
        List of device IDs matching criteria.
    """
    result = []
    for snap in snapshots:
        risks = snap.get("sensor_risks") or {}
        risk_val = float(risks.get(risk_key, 0))
        if snap.get(trend_key) == TrendDirection.RISING.value and risk_val >= ZONE_MIN_SENSOR_FRACTION:
            result.append(snap["device_id"])
    return sorted(result)


def _zone_severity(devices: list[str], snapshots: list[dict]) -> ZoneSeverity:
    """
    Purpose: Classify zone event severity from affected vest risk tiers.

    Inputs:
        devices: Affected device IDs.
        snapshots: All latest snapshots.

    Outputs:
        ZoneSeverity level.
    """
    tiers = {
        snap["risk_tier"]
        for snap in snapshots
        if snap["device_id"] in devices
    }
    if "EMERGENCY" in tiers or "CRITICAL" in tiers:
        return ZoneSeverity.CRITICAL
    if "WARNING" in tiers:
        return ZoneSeverity.ELEVATED
    return ZoneSeverity.ADVISORY


def _recently_logged(event_type: str, recent: dict[str, str], now_iso: str) -> bool:
    """
    Purpose: Debounce duplicate zone events within cooldown window.

    Inputs:
        event_type: Zone event type string.
        recent: Map of event_type to last logged ISO timestamp.
        now_iso: Current ISO timestamp.

    Outputs:
        True if event type was logged recently.
    """
    last = recent.get(event_type)
    if not last:
        return False
    try:
        last_ts = datetime.fromisoformat(last)
        now_ts = datetime.fromisoformat(now_iso)
        if last_ts.tzinfo is None:
            last_ts = last_ts.replace(tzinfo=timezone.utc)
        if now_ts.tzinfo is None:
            now_ts = now_ts.replace(tzinfo=timezone.utc)
        return (now_ts - last_ts).total_seconds() < ZONE_DEBOUNCE_SECONDS
    except ValueError:
        return False


def _evacuation_action(tier: RiskTier, pre_alert: bool, score: float) -> str:
    """
    Purpose: Recommend supervisor action based on priority analysis.

    Inputs:
        tier: Current risk tier.
        pre_alert: MineGuard Pulse active flag.
        score: Computed priority score.

    Outputs:
        Human-readable action string.
    """
    if tier == RiskTier.EMERGENCY or score >= 85:
        return "IMMEDIATE EVACUATION"
    if tier == RiskTier.CRITICAL or score >= 65:
        return "EVACUATE — contact miner now"
    if tier == RiskTier.WARNING or pre_alert or score >= 45:
        return "WARN — monitor closely, prepare evacuation"
    if tier == RiskTier.WATCH or score >= 25:
        return "WATCH — check status"
    return "MONITOR — no action required"
