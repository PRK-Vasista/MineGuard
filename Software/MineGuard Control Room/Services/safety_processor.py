"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard safety intelligence pipeline — runs on every ingested reading.
"""

import logging
import threading
from collections import deque

from Core.database import Database
from Core.models import VestReading
from Core.safety_models import RiskTier, SafetyAssessment
from Services.intelligence_processor import IntelligenceProcessor
from Core.safety_engine import assess_reading

logger = logging.getLogger(__name__)

TIER_RANK = {
    RiskTier.SAFE: 0,
    RiskTier.WATCH: 1,
    RiskTier.WARNING: 2,
    RiskTier.CRITICAL: 3,
    RiskTier.EMERGENCY: 4,
}

HISTORY_SIZE = 8


class SafetyProcessor:
    """Compute MSI, store snapshots, and auto-log incidents for each reading."""

    def __init__(self, database: Database) -> None:
        """
        Purpose: Initialize processor with database and per-device history buffers.

        Inputs:
            database: Shared Database instance.

        Outputs:
            None.
        """
        self.database = database
        self._lock = threading.Lock()
        self._history: dict[str, deque[VestReading]] = {}
        self._last_tier: dict[str, RiskTier] = {}
        self._intelligence = IntelligenceProcessor(database)

    def __call__(self, reading: VestReading, reading_id: int) -> None:
        """
        Purpose: Assess safety, persist snapshot, and log incidents if needed.

        Inputs:
            reading: Normalized vest telemetry just stored.
            reading_id: Database row ID of the reading.

        Outputs:
            None. Errors are logged, not raised.
        """
        try:
            with self._lock:
                buffer = self._history.setdefault(reading.device_id, deque(maxlen=HISTORY_SIZE))
                history = list(buffer)
                assessment = assess_reading(reading, history, reading_id=reading_id)
                buffer.append(reading)

            self.database.insert_safety_snapshot(assessment, reading.recorded_at.isoformat())
            self._maybe_log_incident(reading, assessment)
            self._intelligence.process(reading, reading_id, assessment)

            if assessment.pre_alert:
                logger.warning(
                    "MineGuard Pulse pre-alert device=%s MSI=%.1f reason=%s",
                    reading.device_id,
                    assessment.msi,
                    assessment.pre_alert_reason,
                )
        except Exception:
            logger.exception("Safety processing failed for %s", reading.device_id)

    def _maybe_log_incident(self, reading: VestReading, assessment: SafetyAssessment) -> None:
        """
        Purpose: Create incident records on tier escalation, pre-alert, or firmware alert.

        Inputs:
            reading: Source telemetry.
            assessment: Computed safety assessment.

        Outputs:
            None.
        """
        device = reading.device_id
        prev = self._last_tier.get(device)
        current = assessment.risk_tier
        ts = reading.recorded_at.isoformat()
        snapshot = assessment.to_dict()

        if reading.alert:
            self._insert_incident(
                device, ts, "FIRMWARE_ALERT", current, assessment,
                f"Hardware alert on {device} — MSI {assessment.msi:.1f}",
                snapshot,
            )
        elif assessment.pre_alert:
            self._insert_incident(
                device, ts, "PRE_ALERT", current, assessment,
                f"MineGuard Pulse: {assessment.pre_alert_reason}",
                snapshot,
            )
        elif prev is not None and TIER_RANK[current] > TIER_RANK[prev]:
            self._insert_incident(
                device, ts, "TIER_ESCALATION", current, assessment,
                f"Risk escalated {prev.value} → {current.value} on {device}",
                snapshot,
            )

        with self._lock:
            self._last_tier[device] = current

    def _insert_incident(
        self,
        device_id: str,
        recorded_at: str,
        incident_type: str,
        tier: RiskTier,
        assessment: SafetyAssessment,
        summary: str,
        snapshot: dict,
    ) -> None:
        """
        Purpose: Persist one incident record to the database.

        Inputs:
            device_id, recorded_at, incident_type, tier, assessment, summary, snapshot.

        Outputs:
            None.
        """
        try:
            self.database.insert_incident(
                device_id=device_id,
                recorded_at=recorded_at,
                incident_type=incident_type,
                risk_tier=tier.value,
                msi=assessment.msi,
                summary=summary,
                snapshot=snapshot,
            )
        except Exception:
            logger.exception("Failed to log incident for %s", device_id)
