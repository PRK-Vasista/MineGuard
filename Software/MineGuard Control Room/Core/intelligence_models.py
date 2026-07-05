"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Data models for MineGuard advanced intelligence features.
"""

from dataclasses import asdict, dataclass, field
from enum import Enum


class IngestMode(str, Enum):
    """How a reading arrived at the control room."""

    LIVE = "live"
    OFFLINE_DELAYED = "offline_delayed"
    OFFLINE_BATCH = "offline_batch"


class ZoneEventType(str, Enum):
    """Cross-vest localized hazard classifications."""

    ZONE_METHANE = "ZONE_METHANE"
    ZONE_CO = "ZONE_CO"
    ZONE_H2S = "ZONE_H2S"
    ZONE_MULTI_GAS = "ZONE_MULTI_GAS"


class ZoneSeverity(str, Enum):
    """Severity of a detected zone event."""

    ADVISORY = "ADVISORY"
    ELEVATED = "ELEVATED"
    CRITICAL = "CRITICAL"


@dataclass
class DeviceBaseline:
    """Personal MSI/gas baseline for one miner vest."""

    device_id: str
    baseline_msi: float
    msi_variance: float
    mq2_baseline: float
    mq7_baseline: float
    mq136_baseline: float
    sample_count: int
    updated_at: str

    def to_dict(self) -> dict:
        """
        Purpose: Serialize baseline for API responses.

        Inputs:
            None.

        Outputs:
            Dictionary representation.
        """
        return asdict(self)


@dataclass
class EvacuationPriority:
    """Ranked evacuation urgency for one vest."""

    device_id: str
    priority_score: float
    rank: int
    msi: float
    risk_tier: str
    pre_alert: bool
    baseline_deviation: float
    action: str
    factors: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """
        Purpose: Serialize evacuation priority for API responses.

        Inputs:
            None.

        Outputs:
            Dictionary with rounded priority_score.
        """
        data = asdict(self)
        data["priority_score"] = round(self.priority_score, 1)
        data["baseline_deviation"] = round(self.baseline_deviation, 1)
        data["pre_alert"] = int(self.pre_alert)
        return data


@dataclass
class ZoneEvent:
    """Cross-vest localized hazard event."""

    zone_id: str
    event_type: ZoneEventType
    severity: ZoneSeverity
    affected_devices: list[str]
    summary: str
    detected_at: str
    metrics: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """
        Purpose: Serialize zone event for API and storage.

        Inputs:
            None.

        Outputs:
            Dictionary with string enum values.
        """
        return {
            "zone_id": self.zone_id,
            "event_type": self.event_type.value,
            "severity": self.severity.value,
            "affected_devices": self.affected_devices,
            "summary": self.summary,
            "detected_at": self.detected_at,
            "metrics": self.metrics,
        }


@dataclass
class SyncGapRecord:
    """Offline telemetry gap detected during reconciliation."""

    device_id: str
    gap_start: str
    gap_end: str
    gap_seconds: float
    ingest_mode: str
    resolved_by_reading_id: int

    def to_dict(self) -> dict:
        """
        Purpose: Serialize sync gap for API responses.

        Inputs:
            None.

        Outputs:
            Dictionary representation.
        """
        data = asdict(self)
        data["gap_seconds"] = round(self.gap_seconds, 1)
        return data
