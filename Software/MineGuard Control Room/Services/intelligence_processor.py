"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Orchestrates baseline tracking, zone detection, and offline reconciliation.
"""

import logging
import threading
from datetime import datetime, timezone

from Core.database import Database
from Core.intelligence_engine import (
    classify_ingest_mode,
    detect_zone_events,
    update_baseline,
)
from Core.intelligence_models import DeviceBaseline, IngestMode
from Core.models import VestReading
from Core.safety_engine import assess_reading
from Core.safety_models import SafetyAssessment

logger = logging.getLogger(__name__)


class IntelligenceProcessor:
    """Advanced MineGuard intelligence pipeline — runs after each reading."""

    def __init__(self, database: Database) -> None:
        """
        Purpose: Initialize intelligence processor with database access.

        Inputs:
            database: Shared Database instance.

        Outputs:
            None.
        """
        self.database = database
        self._lock = threading.Lock()
        self._last_zone_logged: dict[str, str] = {}

    def process(
        self,
        reading: VestReading,
        reading_id: int,
        assessment: SafetyAssessment,
    ) -> None:
        """
        Purpose: Run baseline update, offline reconciliation, and zone detection.

        Inputs:
            reading: Stored vest telemetry.
            reading_id: Database row ID.
            assessment: Completed safety assessment for this reading.

        Outputs:
            None. Errors logged, never raised to callers.
        """
        try:
            ts = reading.recorded_at.isoformat()
            last_at = self.database.get_last_reading_time(reading.device_id, exclude_id=reading_id)

            ingest_mode, lag_s, gap = classify_ingest_mode(reading, last_at)
            self.database.update_reading_ingest_meta(reading_id, ingest_mode.value, lag_s)

            if gap is not None:
                gap.resolved_by_reading_id = reading_id
                gap_id = self.database.insert_sync_gap(gap)
                self.database.insert_incident(
                    device_id=reading.device_id,
                    recorded_at=ts,
                    incident_type="SYNC_GAP",
                    risk_tier=assessment.risk_tier.value,
                    msi=assessment.msi,
                    summary=(
                        f"Telemetry gap {gap.gap_seconds:.0f}s reconciled on {reading.device_id} "
                        f"({ingest_mode.value})"
                    ),
                    snapshot=assessment.to_dict(),
                )
                logger.info(
                    "Sync gap #%s device=%s duration=%.0fs mode=%s",
                    gap_id,
                    reading.device_id,
                    gap.gap_seconds,
                    ingest_mode.value,
                )

            baseline_row = self.database.get_baseline(reading.device_id)
            current = _baseline_from_row(baseline_row) if baseline_row else None
            updated = update_baseline(current, reading, assessment.msi, ts)
            self.database.upsert_baseline(updated)

            if ingest_mode != IngestMode.LIVE:
                deviation = abs(assessment.msi - updated.baseline_msi) if updated.sample_count >= 5 else 0
                if deviation > 15:
                    self.database.insert_incident(
                        device_id=reading.device_id,
                        recorded_at=ts,
                        incident_type="BASELINE_ANOMALY",
                        risk_tier=assessment.risk_tier.value,
                        msi=assessment.msi,
                        summary=(
                            f"Post-sync MSI {assessment.msi:.1f} deviates from personal baseline "
                            f"{updated.baseline_msi:.1f} on {reading.device_id}"
                        ),
                        snapshot=assessment.to_dict(),
                    )

            self._check_zone_events(ts)

        except Exception:
            logger.exception("Intelligence processing failed for %s", reading.device_id)

    def _check_zone_events(self, detected_at: str) -> None:
        """
        Purpose: Evaluate fleet for cross-vest zone events and persist new ones.

        Inputs:
            detected_at: ISO timestamp for event detection.

        Outputs:
            None.
        """
        snapshots = self.database.get_latest_safety_by_device()
        if len(snapshots) < 2:
            return

        with self._lock:
            recent = dict(self._last_zone_logged)

        events = detect_zone_events(snapshots, recent, detected_at)
        for event in events:
            self.database.insert_zone_event(event)
            with self._lock:
                self._last_zone_logged[event.event_type.value] = detected_at
            self.database.insert_incident(
                device_id=event.affected_devices[0],
                recorded_at=detected_at,
                incident_type="ZONE_EVENT",
                risk_tier=event.severity.value,
                msi=0,
                summary=event.summary,
                snapshot=event.to_dict(),
            )
            logger.warning("Zone event: %s — %s", event.event_type.value, event.summary)


def _baseline_from_row(row: dict) -> DeviceBaseline:
    """
    Purpose: Convert database baseline row to DeviceBaseline model.

    Inputs:
        row: Baseline dict from database.

    Outputs:
        DeviceBaseline instance.
    """
    return DeviceBaseline(
        device_id=row["device_id"],
        baseline_msi=float(row["baseline_msi"]),
        msi_variance=float(row["msi_variance"]),
        mq2_baseline=float(row["mq2_baseline"]),
        mq7_baseline=float(row["mq7_baseline"]),
        mq136_baseline=float(row["mq136_baseline"]),
        sample_count=int(row["sample_count"]),
        updated_at=row["updated_at"],
    )
