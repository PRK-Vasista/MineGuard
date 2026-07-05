"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

SQLite persistence for readings and alerts.
"""

import json
import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from Config.settings import settings
from Core.exceptions import DatabaseError
from Core.models import VestReading
from Core.intelligence_models import DeviceBaseline, SyncGapRecord, ZoneEvent
from Core.safety_models import SafetyAssessment

logger = logging.getLogger(__name__)


class Database:
    """Thread-safe SQLite store for vest telemetry and alert events."""

    def __init__(self, path: str | Path | None = None) -> None:
        """
        Purpose: Initialize database connection and ensure schema exists.

        Inputs:
            path: Optional override for SQLite file path.

        Outputs:
            None. Raises DatabaseError if schema creation fails.
        """
        self.path = str(path or settings.database_path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        try:
            self._init_schema()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize database: {exc}") from exc

    @contextmanager
    def _connection(self):
        """
        Purpose: Provide a transactional SQLite connection.

        Inputs:
            None.

        Outputs:
            Yields sqlite3.Connection; commits on success, rolls back on error.
        """
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        """
        Purpose: Create readings and alert_events tables if not present.

        Inputs:
            None.

        Outputs:
            None.
        """
        with self._lock, self._connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS readings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    uptime_s INTEGER,
                    mq2_raw INTEGER, mq2_ppm REAL,
                    mq7_raw INTEGER, mq7_ppm REAL,
                    mq135_raw INTEGER, mq135_ppm REAL,
                    mq136_raw INTEGER, mq136_ppm REAL,
                    temp_c REAL, hum_pct REAL,
                    alert INTEGER NOT NULL DEFAULT 0,
                    format_version TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_readings_device_time
                    ON readings(device_id, recorded_at DESC);
                CREATE TABLE IF NOT EXISTS alert_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    message TEXT NOT NULL,
                    mq2_ppm REAL, mq7_ppm REAL, mq135_ppm REAL, mq136_ppm REAL,
                    temp_c REAL, hum_pct REAL
                );
                CREATE INDEX IF NOT EXISTS idx_alerts_time ON alert_events(recorded_at DESC);
                CREATE TABLE IF NOT EXISTS safety_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    reading_id INTEGER,
                    recorded_at TEXT NOT NULL,
                    msi REAL NOT NULL,
                    risk_tier TEXT NOT NULL,
                    composite_risk REAL NOT NULL,
                    environmental_stress REAL NOT NULL,
                    pre_alert INTEGER NOT NULL DEFAULT 0,
                    pre_alert_reason TEXT,
                    mq2_trend TEXT,
                    mq7_trend TEXT,
                    mq136_trend TEXT,
                    sensor_risks_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_safety_device_time
                    ON safety_snapshots(device_id, recorded_at DESC);
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    incident_type TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    msi REAL,
                    summary TEXT NOT NULL,
                    snapshot_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_incidents_time ON incidents(recorded_at DESC);
                CREATE TABLE IF NOT EXISTS device_baselines (
                    device_id TEXT PRIMARY KEY,
                    baseline_msi REAL NOT NULL,
                    msi_variance REAL NOT NULL DEFAULT 0,
                    mq2_baseline REAL NOT NULL DEFAULT 0,
                    mq7_baseline REAL NOT NULL DEFAULT 0,
                    mq136_baseline REAL NOT NULL DEFAULT 0,
                    sample_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS zone_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    zone_id TEXT NOT NULL,
                    detected_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    affected_devices_json TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    metrics_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_zone_events_time ON zone_events(detected_at DESC);
                CREATE TABLE IF NOT EXISTS sync_gaps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    gap_start TEXT NOT NULL,
                    gap_end TEXT NOT NULL,
                    gap_seconds REAL NOT NULL,
                    ingest_mode TEXT NOT NULL,
                    resolved_by_reading_id INTEGER,
                    logged_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_sync_gaps_time ON sync_gaps(logged_at DESC);
                """
            )
            _ensure_column(conn, "readings", "ingest_mode", "TEXT DEFAULT 'live'")
            _ensure_column(conn, "readings", "ingest_lag_s", "REAL DEFAULT 0")
        logger.info("Database ready at %s", self.path)

    def insert_reading(self, reading: VestReading) -> int:
        """
        Purpose: Persist one telemetry reading; log alert event if threshold breached.

        Inputs:
            reading: Normalized VestReading from ingest pipeline.

        Outputs:
            Integer row ID of inserted reading.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO readings (
                        device_id, source, recorded_at, uptime_s,
                        mq2_raw, mq2_ppm, mq7_raw, mq7_ppm,
                        mq135_raw, mq135_ppm, mq136_raw, mq136_ppm,
                        temp_c, hum_pct, alert, format_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reading.device_id,
                        reading.source,
                        reading.recorded_at.isoformat(),
                        reading.uptime_s,
                        reading.mq2_raw,
                        reading.mq2_ppm,
                        reading.mq7_raw,
                        reading.mq7_ppm,
                        reading.mq135_raw,
                        reading.mq135_ppm,
                        reading.mq136_raw,
                        reading.mq136_ppm,
                        reading.temp_c,
                        reading.hum_pct,
                        int(reading.alert),
                        reading.format_version,
                    ),
                )
                row_id = cursor.lastrowid

                if reading.alert:
                    conn.execute(
                        """
                        INSERT INTO alert_events (
                            device_id, recorded_at, message,
                            mq2_ppm, mq7_ppm, mq135_ppm, mq136_ppm, temp_c, hum_pct
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            reading.device_id,
                            reading.recorded_at.isoformat(),
                            _alert_message(reading),
                            reading.mq2_ppm,
                            reading.mq7_ppm,
                            reading.mq135_ppm,
                            reading.mq136_ppm,
                            reading.temp_c,
                            reading.hum_pct,
                        ),
                    )
                return row_id
        except sqlite3.Error as exc:
            raise DatabaseError(f"Insert failed: {exc}") from exc

    def get_latest_by_device(self) -> list[dict[str, Any]]:
        """
        Purpose: Return the most recent reading for each known device.

        Inputs:
            None.

        Outputs:
            List of reading dictionaries, one per device_id.
        """
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                """
                SELECT r.* FROM readings r
                INNER JOIN (
                    SELECT device_id, MAX(id) AS max_id FROM readings GROUP BY device_id
                ) latest ON r.id = latest.max_id
                ORDER BY r.device_id
                """
            ).fetchall()
            return [_row_to_dict(row) for row in rows]

    def get_history(self, device_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        """
        Purpose: Fetch historical readings newest-first.

        Inputs:
            device_id: Optional filter; None returns all devices.
            limit: Max rows (clamped 1–1000).

        Outputs:
            List of reading dictionaries.
        """
        limit = max(1, min(limit, 1000))
        with self._lock, self._connection() as conn:
            if device_id:
                rows = conn.execute(
                    "SELECT * FROM readings WHERE device_id = ? ORDER BY id DESC LIMIT ?",
                    (device_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM readings ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [_row_to_dict(row) for row in rows]

    def get_alerts(self, limit: int = 50) -> list[dict[str, Any]]:
        """
        Purpose: Fetch recent alert events.

        Inputs:
            limit: Max rows (clamped 1–500).

        Outputs:
            List of alert event dictionaries.
        """
        limit = max(1, min(limit, 500))
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM alert_events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_stats(self) -> dict[str, Any]:
        """
        Purpose: Return aggregate counters for dashboard summary.

        Inputs:
            None.

        Outputs:
            Dict with total_readings, total_alerts, active_devices, last_reading_at.
        """
        with self._lock, self._connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
            alerts = conn.execute("SELECT COUNT(*) FROM alert_events").fetchone()[0]
            devices = conn.execute("SELECT COUNT(DISTINCT device_id) FROM readings").fetchone()[0]
            last = conn.execute("SELECT MAX(recorded_at) FROM readings").fetchone()[0]
        return {
            "total_readings": total,
            "total_alerts": alerts,
            "active_devices": devices,
            "last_reading_at": last,
        }

    def insert_safety_snapshot(self, assessment: SafetyAssessment, recorded_at: str) -> int:
        """
        Purpose: Persist a MineGuard safety assessment linked to a reading.

        Inputs:
            assessment: Computed SafetyAssessment from safety engine.
            recorded_at: ISO timestamp from the source reading.

        Outputs:
            Integer row ID of inserted snapshot.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO safety_snapshots (
                        device_id, reading_id, recorded_at, msi, risk_tier,
                        composite_risk, environmental_stress, pre_alert,
                        pre_alert_reason, mq2_trend, mq7_trend, mq136_trend,
                        sensor_risks_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        assessment.device_id,
                        assessment.reading_id,
                        recorded_at,
                        assessment.msi,
                        assessment.risk_tier.value,
                        assessment.composite_risk,
                        assessment.environmental_stress,
                        int(assessment.pre_alert),
                        assessment.pre_alert_reason,
                        assessment.mq2_trend.value,
                        assessment.mq7_trend.value,
                        assessment.mq136_trend.value,
                        json.dumps(assessment.sensor_risks),
                    ),
                )
                return cursor.lastrowid
        except sqlite3.Error as exc:
            raise DatabaseError(f"Safety snapshot insert failed: {exc}") from exc

    def insert_incident(
        self,
        device_id: str,
        recorded_at: str,
        incident_type: str,
        risk_tier: str,
        msi: float,
        summary: str,
        snapshot: dict,
    ) -> int:
        """
        Purpose: Log a MineGuard incident for audit and control room review.

        Inputs:
            device_id: Vest identifier.
            recorded_at: ISO timestamp.
            incident_type: e.g. TIER_ESCALATION, PRE_ALERT, FIRMWARE_ALERT.
            risk_tier: Risk tier at time of incident.
            msi: MSI at time of incident.
            summary: Human-readable incident description.
            snapshot: Full assessment dict stored as JSON.

        Outputs:
            Integer row ID of inserted incident.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO incidents (
                        device_id, recorded_at, incident_type, risk_tier,
                        msi, summary, snapshot_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        device_id,
                        recorded_at,
                        incident_type,
                        risk_tier,
                        msi,
                        summary,
                        json.dumps(snapshot),
                    ),
                )
                return cursor.lastrowid
        except sqlite3.Error as exc:
            raise DatabaseError(f"Incident insert failed: {exc}") from exc

    def get_latest_safety_by_device(self) -> list[dict[str, Any]]:
        """
        Purpose: Return the most recent safety snapshot for each device.

        Inputs:
            None.

        Outputs:
            List of safety snapshot dictionaries, one per device.
        """
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                """
                SELECT s.* FROM safety_snapshots s
                INNER JOIN (
                    SELECT device_id, MAX(id) AS max_id
                    FROM safety_snapshots GROUP BY device_id
                ) latest ON s.id = latest.max_id
                ORDER BY s.msi ASC
                """
            ).fetchall()
            return [_safety_row_to_dict(row) for row in rows]

    def get_safety_history(self, device_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """
        Purpose: Fetch MSI history for one device newest-first.

        Inputs:
            device_id: Vest identifier.
            limit: Max rows (clamped 1–500).

        Outputs:
            List of safety snapshot dictionaries.
        """
        limit = max(1, min(limit, 500))
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM safety_snapshots WHERE device_id = ? ORDER BY id DESC LIMIT ?",
                (device_id, limit),
            ).fetchall()
            return [_safety_row_to_dict(row) for row in rows]

    def get_incidents(self, limit: int = 50) -> list[dict[str, Any]]:
        """
        Purpose: Fetch recent MineGuard incidents.

        Inputs:
            limit: Max rows (clamped 1–500).

        Outputs:
            List of incident dictionaries with parsed snapshot_json.
        """
        limit = max(1, min(limit, 500))
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM incidents ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [_incident_row_to_dict(row) for row in rows]

    def update_reading_ingest_meta(self, reading_id: int, ingest_mode: str, lag_s: float) -> None:
        """
        Purpose: Tag a reading with ingest mode and lag after intelligence analysis.

        Inputs:
            reading_id: Row ID in readings table.
            ingest_mode: live, offline_delayed, or offline_batch.
            lag_s: Seconds between reading timestamp and ingest time.

        Outputs:
            None.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                conn.execute(
                    "UPDATE readings SET ingest_mode = ?, ingest_lag_s = ? WHERE id = ?",
                    (ingest_mode, lag_s, reading_id),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Ingest meta update failed: {exc}") from exc

    def get_last_reading_time(self, device_id: str, exclude_id: int | None = None) -> str | None:
        """
        Purpose: Fetch timestamp of the prior reading for gap detection.

        Inputs:
            device_id: Vest identifier.
            exclude_id: Optional reading ID to skip (current reading).

        Outputs:
            ISO timestamp string or None if no prior reading.
        """
        with self._lock, self._connection() as conn:
            if exclude_id:
                row = conn.execute(
                    """
                    SELECT recorded_at FROM readings
                    WHERE device_id = ? AND id != ?
                    ORDER BY id DESC LIMIT 1
                    """,
                    (device_id, exclude_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT recorded_at FROM readings WHERE device_id = ? ORDER BY id DESC LIMIT 1",
                    (device_id,),
                ).fetchone()
            return row[0] if row else None

    def upsert_baseline(self, baseline: DeviceBaseline) -> None:
        """
        Purpose: Insert or update personal MSI baseline for a device.

        Inputs:
            baseline: DeviceBaseline profile.

        Outputs:
            None.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                conn.execute(
                    """
                    INSERT INTO device_baselines (
                        device_id, baseline_msi, msi_variance,
                        mq2_baseline, mq7_baseline, mq136_baseline,
                        sample_count, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(device_id) DO UPDATE SET
                        baseline_msi = excluded.baseline_msi,
                        msi_variance = excluded.msi_variance,
                        mq2_baseline = excluded.mq2_baseline,
                        mq7_baseline = excluded.mq7_baseline,
                        mq136_baseline = excluded.mq136_baseline,
                        sample_count = excluded.sample_count,
                        updated_at = excluded.updated_at
                    """,
                    (
                        baseline.device_id,
                        baseline.baseline_msi,
                        baseline.msi_variance,
                        baseline.mq2_baseline,
                        baseline.mq7_baseline,
                        baseline.mq136_baseline,
                        baseline.sample_count,
                        baseline.updated_at,
                    ),
                )
        except sqlite3.Error as exc:
            raise DatabaseError(f"Baseline upsert failed: {exc}") from exc

    def get_baseline(self, device_id: str) -> dict[str, Any] | None:
        """
        Purpose: Fetch personal baseline for one device.

        Inputs:
            device_id: Vest identifier.

        Outputs:
            Baseline dict or None.
        """
        with self._lock, self._connection() as conn:
            row = conn.execute(
                "SELECT * FROM device_baselines WHERE device_id = ?",
                (device_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_all_baselines(self) -> list[dict[str, Any]]:
        """
        Purpose: Fetch all device baseline profiles.

        Inputs:
            None.

        Outputs:
            List of baseline dicts.
        """
        with self._lock, self._connection() as conn:
            rows = conn.execute("SELECT * FROM device_baselines ORDER BY device_id").fetchall()
            return [dict(row) for row in rows]

    def insert_sync_gap(self, gap: SyncGapRecord) -> int:
        """
        Purpose: Log an offline telemetry gap reconciliation record.

        Inputs:
            gap: SyncGapRecord with gap timing and device info.

        Outputs:
            Integer row ID.

        Raises:
            DatabaseError: On SQLite failure.
        """
        from datetime import datetime, timezone

        try:
            with self._lock, self._connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO sync_gaps (
                        device_id, gap_start, gap_end, gap_seconds,
                        ingest_mode, resolved_by_reading_id, logged_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        gap.device_id,
                        gap.gap_start,
                        gap.gap_end,
                        gap.gap_seconds,
                        gap.ingest_mode,
                        gap.resolved_by_reading_id,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                return cursor.lastrowid
        except sqlite3.Error as exc:
            raise DatabaseError(f"Sync gap insert failed: {exc}") from exc

    def insert_zone_event(self, event: ZoneEvent) -> int:
        """
        Purpose: Persist a cross-vest zone hazard event.

        Inputs:
            event: ZoneEvent from intelligence engine.

        Outputs:
            Integer row ID.

        Raises:
            DatabaseError: On SQLite failure.
        """
        try:
            with self._lock, self._connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO zone_events (
                        zone_id, detected_at, event_type, severity,
                        affected_devices_json, summary, metrics_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event.zone_id,
                        event.detected_at,
                        event.event_type.value,
                        event.severity.value,
                        json.dumps(event.affected_devices),
                        event.summary,
                        json.dumps(event.metrics),
                    ),
                )
                return cursor.lastrowid
        except sqlite3.Error as exc:
            raise DatabaseError(f"Zone event insert failed: {exc}") from exc

    def get_zone_events(self, limit: int = 50) -> list[dict[str, Any]]:
        """
        Purpose: Fetch recent zone events.

        Inputs:
            limit: Max rows (clamped 1–500).

        Outputs:
            List of zone event dicts with parsed JSON fields.
        """
        limit = max(1, min(limit, 500))
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM zone_events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [_zone_row_to_dict(row) for row in rows]

    def get_sync_gaps(self, limit: int = 50) -> list[dict[str, Any]]:
        """
        Purpose: Fetch recent offline sync gap records.

        Inputs:
            limit: Max rows (clamped 1–500).

        Outputs:
            List of sync gap dicts.
        """
        limit = max(1, min(limit, 500))
        with self._lock, self._connection() as conn:
            rows = conn.execute(
                "SELECT * FROM sync_gaps ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_records_since(
        self,
        table: str,
        since_iso: str,
        until_iso: str | None = None,
        time_column: str = "recorded_at",
    ) -> list[dict[str, Any]]:
        """
        Purpose: Fetch rows from a table within a time window.

        Inputs:
            table: Table name (readings, safety_snapshots, incidents, zone_events, sync_gaps).
            since_iso: Window start ISO timestamp.
            until_iso: Optional window end ISO timestamp.
            time_column: Timestamp column name for filtering.

        Outputs:
            List of row dicts ordered by time ascending.

        Raises:
            DatabaseError: If table name is not allowed.
        """
        allowed = {
            "readings": "recorded_at",
            "safety_snapshots": "recorded_at",
            "incidents": "recorded_at",
            "zone_events": "detected_at",
            "sync_gaps": "logged_at",
        }
        if table not in allowed:
            raise DatabaseError(f"Table not allowed: {table}")
        col = allowed[table]

        with self._lock, self._connection() as conn:
            if until_iso:
                rows = conn.execute(
                    f"SELECT * FROM {table} WHERE {col} >= ? AND {col} <= ? ORDER BY {col} ASC",
                    (since_iso, until_iso),
                ).fetchall()
            else:
                rows = conn.execute(
                    f"SELECT * FROM {table} WHERE {col} >= ? ORDER BY {col} ASC",
                    (since_iso,),
                ).fetchall()

            if table == "readings":
                return [_row_to_dict(row) for row in rows]
            if table == "safety_snapshots":
                return [_safety_row_to_dict(row) for row in rows]
            if table == "incidents":
                return [_incident_row_to_dict(row) for row in rows]
            if table == "zone_events":
                return [_zone_row_to_dict(row) for row in rows]
            return [dict(row) for row in rows]


def _alert_message(reading: VestReading) -> str:
    """
    Purpose: Build human-readable alert text for storage and UI.

    Inputs:
        reading: Reading with alert=True.

    Outputs:
        Semicolon-separated message string.
    """
    parts = []
    if reading.mq2_ppm >= 500:
        parts.append(f"MQ2 high ({reading.mq2_ppm:.1f} ppm)")
    if reading.mq7_ppm >= 35:
        parts.append(f"CO high ({reading.mq7_ppm:.1f} ppm)")
    if reading.mq136_ppm >= 10:
        parts.append(f"H2S high ({reading.mq136_ppm:.1f} ppm)")
    if reading.temp_c >= 40:
        parts.append(f"Temperature high ({reading.temp_c:.1f} C)")
    return "; ".join(parts) if parts else "Threshold breach detected"


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """
    Purpose: Convert SQLite row to API-friendly dict with boolean alert.

    Inputs:
        row: sqlite3.Row from query.

    Outputs:
        Dictionary representation of row.
    """
    data = dict(row)
    data["alert"] = bool(data.get("alert", 0))
    return data


def _safety_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """
    Purpose: Convert safety snapshot row to API dict with parsed sensor risks.

    Inputs:
        row: sqlite3.Row from safety_snapshots query.

    Outputs:
        Dictionary with pre_alert boolean and sensor_risks object.
    """
    data = dict(row)
    data["pre_alert"] = bool(data.get("pre_alert", 0))
    raw = data.pop("sensor_risks_json", None)
    try:
        data["sensor_risks"] = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        data["sensor_risks"] = {}
    return data


def _incident_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """
    Purpose: Convert incident row to API dict with parsed snapshot.

    Inputs:
        row: sqlite3.Row from incidents query.

    Outputs:
        Dictionary with snapshot object.
    """
    data = dict(row)
    raw = data.pop("snapshot_json", None)
    try:
        data["snapshot"] = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        data["snapshot"] = {}
    return data


def _zone_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """
    Purpose: Convert zone event row to API dict with parsed JSON fields.

    Inputs:
        row: sqlite3.Row from zone_events query.

    Outputs:
        Dictionary with affected_devices and metrics objects.
    """
    data = dict(row)
    for key, target in (("affected_devices_json", "affected_devices"), ("metrics_json", "metrics")):
        raw = data.pop(key, None)
        try:
            data[target] = json.loads(raw) if raw else ([] if target == "affected_devices" else {})
        except json.JSONDecodeError:
            data[target] = [] if target == "affected_devices" else {}
    return data


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """
    Purpose: Add a column to an existing table if not present (schema migration).

    Inputs:
        conn: Active SQLite connection.
        table: Table name.
        column: Column name to add.
        definition: SQL column definition (type + default).

    Outputs:
        None.
    """
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
