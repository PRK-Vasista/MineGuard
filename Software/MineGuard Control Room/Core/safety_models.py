"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard proprietary safety assessment models.
"""

from dataclasses import asdict, dataclass, field
from enum import Enum


class RiskTier(str, Enum):
    """MineGuard five-tier risk classification."""

    SAFE = "SAFE"
    WATCH = "WATCH"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    EMERGENCY = "EMERGENCY"


class TrendDirection(str, Enum):
    """Sensor trend direction over recent samples."""

    RISING = "rising"
    STABLE = "stable"
    FALLING = "falling"


@dataclass
class SafetyAssessment:
    """Proprietary MineGuard safety evaluation for one vest reading."""

    device_id: str
    msi: float
    risk_tier: RiskTier
    composite_risk: float
    environmental_stress: float
    pre_alert: bool
    pre_alert_reason: str | None
    mq2_trend: TrendDirection
    mq7_trend: TrendDirection
    mq136_trend: TrendDirection
    sensor_risks: dict[str, float] = field(default_factory=dict)
    reading_id: int | None = None

    def to_dict(self) -> dict:
        """
        Purpose: Serialize assessment for JSON API responses.

        Inputs:
            None.

        Outputs:
            Dictionary with string enum values and rounded floats.
        """
        data = asdict(self)
        data["risk_tier"] = self.risk_tier.value
        data["mq2_trend"] = self.mq2_trend.value
        data["mq7_trend"] = self.mq7_trend.value
        data["mq136_trend"] = self.mq136_trend.value
        data["pre_alert"] = int(self.pre_alert)
        data["msi"] = round(self.msi, 1)
        data["composite_risk"] = round(self.composite_risk, 3)
        data["environmental_stress"] = round(self.environmental_stress, 3)
        return data
