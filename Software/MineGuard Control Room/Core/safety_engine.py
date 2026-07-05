"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard proprietary safety intelligence engine.
"""

from Core.models import VestReading
from Core.safety_models import RiskTier, SafetyAssessment, TrendDirection
from Core.safety_thresholds import (
    DEFAULT_THRESHOLDS,
    ENV_COUPLING_FACTOR,
    ENV_COUPLING_HUM_PCT,
    ENV_COUPLING_TEMP_C,
    PRE_ALERT_MIN_THRESHOLD_FRACTION,
    PRE_ALERT_RISE_PCT,
    SENSOR_WEIGHTS,
    SafetyThresholds,
)


def assess_reading(
    reading: VestReading,
    history: list[VestReading] | None = None,
    thresholds: SafetyThresholds = DEFAULT_THRESHOLDS,
    reading_id: int | None = None,
) -> SafetyAssessment:
    """
    Purpose: Compute MineGuard Safety Index (MSI) and risk tier for one reading.

    Inputs:
        reading: Current normalized vest telemetry.
        history: Prior readings oldest-first for trend analysis (optional).
        thresholds: Sensor limits and weight configuration.
        reading_id: Optional database row ID to link snapshot.

    Outputs:
        SafetyAssessment with MSI (0–100), tier, trends, and pre-alert flags.
    """
    history = history or []
    sensor_risks = _sensor_risk_map(reading, thresholds)
    env_stress = _environmental_stress(reading, thresholds)
    composite = _weighted_composite(sensor_risks, env_stress)
    msi = max(0.0, min(100.0, 100.0 - composite * 100.0))
    mq2_trend = _trend(history, reading, "mq2_ppm")
    mq7_trend = _trend(history, reading, "mq7_ppm")
    mq136_trend = _trend(history, reading, "mq136_ppm")
    pre_alert, pre_reason = _detect_pre_alert(reading, history, thresholds, mq2_trend, mq7_trend, mq136_trend)
    tier = _classify_tier(msi, sensor_risks, reading.alert, pre_alert)

    return SafetyAssessment(
        device_id=reading.device_id,
        msi=msi,
        risk_tier=tier,
        composite_risk=composite,
        environmental_stress=env_stress,
        pre_alert=pre_alert,
        pre_alert_reason=pre_reason,
        mq2_trend=mq2_trend,
        mq7_trend=mq7_trend,
        mq136_trend=mq136_trend,
        sensor_risks=sensor_risks,
        reading_id=reading_id,
    )


def compute_fleet_health_from_snapshots(snapshots: list[dict]) -> dict:
    """
    Purpose: Aggregate fleet metrics from stored safety snapshot rows.

    Inputs:
        snapshots: Latest safety snapshot dicts from database.

    Outputs:
        Fleet summary dict with fleet_msi, tier counts, and highest-risk device.
    """
    if not snapshots:
        return compute_fleet_health([])

    assessments = []
    for s in snapshots:
        assessments.append(
            SafetyAssessment(
                device_id=s["device_id"],
                msi=float(s["msi"]),
                risk_tier=RiskTier(s["risk_tier"]),
                composite_risk=float(s.get("composite_risk", 0)),
                environmental_stress=float(s.get("environmental_stress", 1)),
                pre_alert=bool(s.get("pre_alert", 0)),
                pre_alert_reason=s.get("pre_alert_reason"),
                mq2_trend=TrendDirection(s.get("mq2_trend", "stable")),
                mq7_trend=TrendDirection(s.get("mq7_trend", "stable")),
                mq136_trend=TrendDirection(s.get("mq136_trend", "stable")),
            )
        )
    return compute_fleet_health(assessments)


def compute_fleet_health(assessments: list[SafetyAssessment]) -> dict:
    """
    Purpose: Aggregate fleet-level MineGuard metrics from per-device assessments.

    Inputs:
        assessments: Latest SafetyAssessment per active vest.

    Outputs:
        Dict with fleet_msi, risk counts, highest-risk device, and pre-alert count.
    """
    if not assessments:
        return {
            "fleet_msi": None,
            "active_vests": 0,
            "tier_counts": {t.value: 0 for t in RiskTier},
            "pre_alert_count": 0,
            "highest_risk_device": None,
            "highest_risk_msi": None,
        }

    tier_counts = {t.value: 0 for t in RiskTier}
    pre_alerts = 0
    for a in assessments:
        tier_counts[a.risk_tier.value] += 1
        if a.pre_alert:
            pre_alerts += 1

    worst = min(assessments, key=lambda a: a.msi)
    fleet_msi = sum(a.msi for a in assessments) / len(assessments)

    return {
        "fleet_msi": round(fleet_msi, 1),
        "active_vests": len(assessments),
        "tier_counts": tier_counts,
        "pre_alert_count": pre_alerts,
        "highest_risk_device": worst.device_id,
        "highest_risk_msi": round(worst.msi, 1),
        "highest_risk_tier": worst.risk_tier.value,
    }


def _sensor_risk_map(reading: VestReading, t: SafetyThresholds) -> dict[str, float]:
    """
    Purpose: Normalize each sensor channel to 0.0–1.5 risk ratio vs threshold.

    Inputs:
        reading: Vest telemetry.
        t: Threshold configuration.

    Outputs:
        Dict of channel name to risk ratio.
    """
    return {
        "mq2": _ratio(reading.mq2_ppm, t.mq2_ppm),
        "mq7": _ratio(reading.mq7_ppm, t.mq7_ppm),
        "mq136": _ratio(reading.mq136_ppm, t.mq136_ppm),
        "mq135": _ratio(reading.mq135_ppm, t.mq135_ppm),
        "temp": _temp_ratio(reading.temp_c, t.temp_baseline_c, t.temp_high_c),
        "hum": _hum_ratio(reading.hum_pct, t.hum_baseline_pct, t.hum_high_pct),
    }


def _ratio(value: float, limit: float) -> float:
    """
    Purpose: Compute capped risk ratio for a PPM channel.

    Inputs:
        value: Measured PPM.
        limit: Warning threshold PPM.

    Outputs:
        Ratio 0.0–1.5 (1.0 = at threshold).
    """
    if value < 0:
        return 0.0
    return min(value / limit, 1.5)


def _temp_ratio(temp_c: float, baseline: float, high: float) -> float:
    """
    Purpose: Scale temperature risk between baseline and high limit.

    Inputs:
        temp_c: Temperature reading (-1 if invalid).
        baseline: Normal operating baseline °C.
        high: High warning threshold °C.

    Outputs:
        Risk ratio 0.0–1.5.
    """
    if temp_c < 0:
        return 0.0
    span = max(high - baseline, 1.0)
    return min(max(temp_c - baseline, 0.0) / span, 1.5)


def _hum_ratio(hum_pct: float, baseline: float, high: float) -> float:
    """
    Purpose: Scale humidity risk between baseline and high limit.

    Inputs:
        hum_pct: Humidity reading (-1 if invalid).
        baseline: Normal baseline %.
        high: High warning threshold %.

    Outputs:
        Risk ratio 0.0–1.5.
    """
    if hum_pct < 0:
        return 0.0
    span = max(high - baseline, 1.0)
    return min(max(hum_pct - baseline, 0.0) / span, 1.5)


def _environmental_stress(reading: VestReading, t: SafetyThresholds) -> float:
    """
    Purpose: Compute heat-humidity coupling factor (MineGuard environmental model).

    Inputs:
        reading: Vest telemetry with temp and humidity.
        t: Threshold configuration.

    Outputs:
        Multiplier >= 1.0 applied to gas risk when hot and humid underground.
    """
    if reading.temp_c < 0 or reading.hum_pct < 0:
        return 1.0
    if reading.temp_c >= ENV_COUPLING_TEMP_C and reading.hum_pct >= ENV_COUPLING_HUM_PCT:
        return ENV_COUPLING_FACTOR
    return 1.0


def _weighted_composite(sensor_risks: dict[str, float], env_stress: float) -> float:
    """
    Purpose: Combine weighted sensor risks with environmental amplification.

    Inputs:
        sensor_risks: Per-channel risk ratios.
        env_stress: Environmental coupling multiplier.

    Outputs:
        Composite risk score 0.0–~1.5 used to derive MSI.
    """
    gas_keys = ("mq2", "mq7", "mq136", "mq135")
    env_keys = ("temp", "hum")
    gas_risk = sum(sensor_risks[k] * SENSOR_WEIGHTS[k] for k in gas_keys)
    env_risk = sum(sensor_risks[k] * SENSOR_WEIGHTS[k] for k in env_keys)
    return min(gas_risk * env_stress + env_risk, 1.5)


def _trend(history: list[VestReading], current: VestReading, field: str) -> TrendDirection:
    """
    Purpose: Detect rising/stable/falling trend for a sensor field.

    Inputs:
        history: Prior readings oldest-first.
        current: Latest reading.
        field: Attribute name on VestReading (e.g. mq2_ppm).

    Outputs:
        TrendDirection enum value.
    """
    if len(history) < 2:
        return TrendDirection.STABLE

    values = [getattr(r, field) for r in history[-4:] if getattr(r, field, -1) >= 0]
    current_val = getattr(current, field)
    if current_val < 0 or len(values) < 2:
        return TrendDirection.STABLE

    values.append(current_val)
    delta = values[-1] - values[0]
    span = max(abs(values[0]), 1.0)
    pct_change = (delta / span) * 100.0

    if pct_change >= 8.0:
        return TrendDirection.RISING
    if pct_change <= -8.0:
        return TrendDirection.FALLING
    return TrendDirection.STABLE


def _detect_pre_alert(
    reading: VestReading,
    history: list[VestReading],
    t: SafetyThresholds,
    mq2_trend: TrendDirection,
    mq7_trend: TrendDirection,
    mq136_trend: TrendDirection,
) -> tuple[bool, str | None]:
    """
    Purpose: MineGuard Pulse — early warning before firmware threshold breach.

    Inputs:
        reading: Current telemetry.
        history: Prior readings for rise-rate detection.
        t: Thresholds.
        mq2_trend, mq7_trend, mq136_trend: Computed trend directions.

    Outputs:
        Tuple (pre_alert flag, human-readable reason or None).
    """
    if reading.alert:
        return False, None

    reasons: list[str] = []
    checks = [
        ("mq2_ppm", "Methane (MQ-2)", t.mq2_ppm, mq2_trend),
        ("mq7_ppm", "CO (MQ-7)", t.mq7_ppm, mq7_trend),
        ("mq136_ppm", "H₂S (MQ-136)", t.mq136_ppm, mq136_trend),
    ]

    for field, label, limit, trend in checks:
        value = getattr(reading, field)
        if value < 0 or trend != TrendDirection.RISING:
            continue
        if value < limit * PRE_ALERT_MIN_THRESHOLD_FRACTION:
            continue
        if len(history) >= 2:
            oldest = getattr(history[0], field)
            if oldest >= 0 and oldest > 0:
                rise_pct = ((value - oldest) / oldest) * 100.0
                if rise_pct >= PRE_ALERT_RISE_PCT:
                    reasons.append(f"{label} rising +{rise_pct:.0f}%")

    if not reasons:
        return False, None
    return True, "; ".join(reasons)


def _classify_tier(
    msi: float,
    sensor_risks: dict[str, float],
    firmware_alert: bool,
    pre_alert: bool,
) -> RiskTier:
    """
    Purpose: Map MSI and sensor state to MineGuard five-tier risk level.

    Inputs:
        msi: MineGuard Safety Index 0–100.
        sensor_risks: Per-channel risk ratios.
        firmware_alert: Hardware alert flag from vest.
        pre_alert: MineGuard Pulse pre-alert flag.

    Outputs:
        RiskTier classification.
    """
    any_breach = any(v >= 1.0 for v in sensor_risks.values())
    multi_high = sum(1 for v in sensor_risks.values() if v >= 0.7) >= 2

    if msi < 20 or any_breach:
        return RiskTier.EMERGENCY
    if msi < 40 or multi_high or firmware_alert:
        return RiskTier.CRITICAL
    if msi < 60 or pre_alert:
        return RiskTier.WARNING
    if msi < 80:
        return RiskTier.WATCH
    return RiskTier.SAFE
