"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Flask application factory and background service lifecycle.
"""

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from Config.settings import settings
from Core.models import VestReading
from Core.intelligence_engine import compute_evacuation_priorities
from Core.intelligence_models import DeviceBaseline
from Core.shift_report import build_shift_report
from Core.safety_engine import assess_reading, compute_fleet_health_from_snapshots
from Services.mqtt_ingest import MqttIngestService
from Services.reading_hub import ReadingHub
from Services.safety_processor import SafetyProcessor
from Services.serial_ingest import SerialIngestService

logger = logging.getLogger(__name__)

WEB_DIR = Path(__file__).resolve().parent

settings.ensure_directories()
hub = ReadingHub()
db = hub.database
mqtt_service = MqttIngestService(hub)
serial_service = SerialIngestService(hub)
safety_processor = SafetyProcessor(db)


def create_app() -> Flask:
    """
    Purpose: Build and configure the Flask control room application.

    Inputs:
        None (uses module-level hub, database, and ingest services).

    Outputs:
        Configured Flask app with REST routes and error handlers.
    """
    app = Flask(
        __name__,
        template_folder=str(WEB_DIR / "Templates"),
        static_folder=str(WEB_DIR / "Static"),
    )
    app.config["JSON_SORT_KEYS"] = False

    @app.route("/")
    def dashboard():
        """
        Purpose: Serve the control room dashboard HTML page.

        Inputs:
            None.

        Outputs:
            Rendered dashboard template.
        """
        return render_template("dashboard.html", settings=settings)

    @app.route("/api/health")
    def health():
        """
        Purpose: Report application and ingest connection health.

        Inputs:
            None.

        Outputs:
            JSON with status, timestamps, and MQTT/serial connection flags.
        """
        return jsonify(
            {
                "status": "ok",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "mqtt_enabled": settings.mqtt_enabled,
                "mqtt_connected": mqtt_service.is_connected if settings.mqtt_enabled else None,
                "serial_enabled": settings.serial_enabled,
                "serial_connected": serial_service.is_connected if settings.serial_enabled else None,
            }
        )

    @app.route("/api/stats")
    def stats():
        """
        Purpose: Return aggregate telemetry counters.

        Inputs:
            None.

        Outputs:
            JSON with total_readings, total_alerts, active_devices, last_reading_at.
        """
        return jsonify(db.get_stats())

    @app.route("/api/devices")
    def devices():
        """
        Purpose: List latest reading per known device.

        Inputs:
            None.

        Outputs:
            JSON array of reading objects.
        """
        return jsonify(db.get_latest_by_device())

    @app.route("/api/readings/latest")
    def latest_readings():
        """
        Purpose: Alias for latest reading per device.

        Inputs:
            None.

        Outputs:
            JSON array of reading objects.
        """
        return jsonify(db.get_latest_by_device())

    @app.route("/api/readings/history")
    def history():
        """
        Purpose: Fetch historical readings with optional device filter.

        Inputs:
            Query: device_id (optional), limit (default 100, max 1000).

        Outputs:
            JSON array of reading objects, newest first.
        """
        device_id = request.args.get("device_id")
        limit = request.args.get("limit", 100, type=int)
        return jsonify(db.get_history(device_id=device_id, limit=limit))

    @app.route("/api/alerts")
    def alerts():
        """
        Purpose: Fetch recent alert events.

        Inputs:
            Query: limit (default 50, max 500).

        Outputs:
            JSON array of alert event objects.
        """
        limit = request.args.get("limit", 50, type=int)
        return jsonify(db.get_alerts(limit=limit))

    @app.route("/api/safety/fleet")
    def safety_fleet():
        """
        Purpose: Return MineGuard fleet health summary and per-vest safety snapshots.

        Inputs:
            None.

        Outputs:
            JSON with fleet_msi, tier counts, and ranked vest safety data.
        """
        snapshots = db.get_latest_safety_by_device()
        return jsonify({
            "fleet": compute_fleet_health_from_snapshots(snapshots),
            "vests": snapshots,
        })

    @app.route("/api/safety/device/<device_id>")
    def safety_device(device_id: str):
        """
        Purpose: Return live safety assessment and MSI history for one vest.

        Inputs:
            device_id: Vest identifier from URL path.

        Outputs:
            JSON with current assessment and historical MSI snapshots.
        """
        readings = db.get_history(device_id=device_id, limit=10)
        if not readings:
            return jsonify({"error": "Device not found"}), 404

        latest_row = readings[0]
        reading = _reading_from_row(latest_row)
        history_rows = readings[1:]
        history = [_reading_from_row(r) for r in reversed(history_rows)]
        assessment = assess_reading(reading, history, reading_id=latest_row.get("id"))
        return jsonify({
            "assessment": assessment.to_dict(),
            "history": db.get_safety_history(device_id, limit=30),
        })

    @app.route("/api/incidents")
    def incidents():
        """
        Purpose: Fetch MineGuard auto-logged incident timeline.

        Inputs:
            Query: limit (default 50, max 500).

        Outputs:
            JSON array of incident records.
        """
        limit = request.args.get("limit", 50, type=int)
        return jsonify(db.get_incidents(limit=limit))

    @app.route("/api/intelligence/evacuation")
    def evacuation_priority():
        """
        Purpose: Return ranked evacuation priority list for all active vests.

        Inputs:
            None.

        Outputs:
            JSON with prioritized evacuation list and recommended actions.
        """
        snapshots = db.get_latest_safety_by_device()
        baselines = {
            row["device_id"]: DeviceBaseline(**row)
            for row in db.get_all_baselines()
        }
        readings = {r["device_id"]: r for r in db.get_latest_by_device()}
        priorities = compute_evacuation_priorities(snapshots, baselines, readings)
        return jsonify({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "priorities": [p.to_dict() for p in priorities],
        })

    @app.route("/api/intelligence/zones")
    def zone_events():
        """
        Purpose: Fetch cross-vest localized zone hazard events.

        Inputs:
            Query: limit (default 50).

        Outputs:
            JSON array of zone event records.
        """
        limit = request.args.get("limit", 50, type=int)
        return jsonify(db.get_zone_events(limit=limit))

    @app.route("/api/intelligence/baselines")
    def baselines():
        """
        Purpose: Return personal MSI baselines for all known devices.

        Inputs:
            None.

        Outputs:
            JSON array of device baseline profiles.
        """
        return jsonify(db.get_all_baselines())

    @app.route("/api/intelligence/sync-gaps")
    def sync_gaps():
        """
        Purpose: Return offline telemetry gap reconciliation records.

        Inputs:
            Query: limit (default 50).

        Outputs:
            JSON array of sync gap records.
        """
        limit = request.args.get("limit", 50, type=int)
        return jsonify(db.get_sync_gaps(limit=limit))

    @app.route("/api/reports/shift")
    def shift_report():
        """
        Purpose: Generate a MineGuard Shift Safety Report for a time window.

        Inputs:
            Query: hours (default 8), since (optional ISO start), until (optional ISO end).

        Outputs:
            JSON shift report with summary, per-device stats, and recommendations.
        """
        hours = request.args.get("hours", 8, type=int)
        hours = max(1, min(hours, 72))
        until = request.args.get("until")
        since = request.args.get("since")

        now = datetime.now(timezone.utc)
        end = datetime.fromisoformat(until) if until else now
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        start = datetime.fromisoformat(since) if since else end - timedelta(hours=hours)
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)

        since_iso = start.isoformat()
        until_iso = end.isoformat()

        report = build_shift_report(
            period_start=since_iso,
            period_end=until_iso,
            readings=db.get_records_since("readings", since_iso, until_iso),
            safety_snapshots=db.get_records_since("safety_snapshots", since_iso, until_iso),
            incidents=db.get_records_since("incidents", since_iso, until_iso),
            zone_events=db.get_records_since("zone_events", since_iso, until_iso),
            sync_gaps=db.get_records_since("sync_gaps", since_iso, until_iso),
            baselines=db.get_all_baselines(),
        )
        return jsonify(report)

    @app.errorhandler(404)
    def not_found(_exc):
        """
        Purpose: Handle unknown routes.

        Inputs:
            _exc: Flask exception (unused).

        Outputs:
            JSON error with HTTP 404.
        """
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_error(_exc):
        """
        Purpose: Handle unhandled server errors.

        Inputs:
            _exc: Flask exception (unused).

        Outputs:
            JSON error with HTTP 500; logs stack trace.
        """
        logger.exception("Internal server error")
        return jsonify({"error": "Internal server error"}), 500

    return app


def start_background_services() -> None:
    """
    Purpose: Start MQTT/serial ingest threads and safety processing.

    Inputs:
        None (uses Config.settings feature flags).

    Outputs:
        None. Logs when services are disabled.
    """
    hub.subscribe(safety_processor)

    if settings.mqtt_enabled:
        mqtt_service.start()
    else:
        logger.info("MQTT ingest disabled (MQTT_ENABLED=false)")

    if settings.serial_enabled:
        serial_service.start()
    else:
        logger.info("Serial ingest disabled (SERIAL_ENABLED=false)")


def stop_background_services() -> None:
    """
    Purpose: Gracefully stop all background ingest services.

    Inputs:
        None.

    Outputs:
        None.
    """
    mqtt_service.stop()
    serial_service.stop()


def _reading_from_row(row: dict) -> VestReading:
    """
    Purpose: Reconstruct VestReading from a database row dictionary.

    Inputs:
        row: Reading dict from Database queries.

    Outputs:
        VestReading instance for safety engine input.
    """
    from datetime import datetime

    recorded = row.get("recorded_at")
    if isinstance(recorded, str):
        try:
            recorded_at = datetime.fromisoformat(recorded)
        except ValueError:
            recorded_at = datetime.now(timezone.utc)
    else:
        recorded_at = datetime.now(timezone.utc)

    return VestReading(
        device_id=row["device_id"],
        source=row.get("source", "unknown"),
        mq2_ppm=float(row.get("mq2_ppm", 0)),
        mq7_ppm=float(row.get("mq7_ppm", 0)),
        mq135_ppm=float(row.get("mq135_ppm", 0)),
        mq136_ppm=float(row.get("mq136_ppm", 0)),
        temp_c=float(row.get("temp_c", -1)),
        hum_pct=float(row.get("hum_pct", -1)),
        alert=bool(row.get("alert", 0)),
        mq2_raw=row.get("mq2_raw"),
        mq7_raw=row.get("mq7_raw"),
        mq135_raw=row.get("mq135_raw"),
        mq136_raw=row.get("mq136_raw"),
        uptime_s=row.get("uptime_s"),
        format_version=row.get("format_version", "unknown"),
        recorded_at=recorded_at,
    )
