"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard sensor thresholds aligned with vest firmware.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyThresholds:
    """PPM and environmental limits used by the safety engine."""

    mq2_ppm: float = 500.0
    mq7_ppm: float = 35.0
    mq135_ppm: float = 150.0
    mq136_ppm: float = 10.0
    temp_high_c: float = 40.0
    temp_baseline_c: float = 25.0
    hum_high_pct: float = 90.0
    hum_baseline_pct: float = 70.0


# Mining-weighted channel importance (must sum to 1.0)
SENSOR_WEIGHTS: dict[str, float] = {
    "mq2": 0.30,
    "mq7": 0.25,
    "mq136": 0.20,
    "mq135": 0.10,
    "temp": 0.08,
    "hum": 0.07,
}

# Heat + humidity coupling above these levels amplifies gas risk
ENV_COUPLING_TEMP_C = 32.0
ENV_COUPLING_HUM_PCT = 80.0
ENV_COUPLING_FACTOR = 1.15

# Pre-alert: minimum rise % over trend window to trigger MineGuard Pulse
PRE_ALERT_RISE_PCT = 12.0
PRE_ALERT_MIN_THRESHOLD_FRACTION = 0.40

DEFAULT_THRESHOLDS = SafetyThresholds()
