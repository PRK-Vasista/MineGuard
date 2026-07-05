"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

MineGuard Shift Safety Report generator.
"""

from datetime import datetime, timezone
from typing import Any


def build_shift_report(
    period_start: str,
    period_end: str,
    readings: list[dict[str, Any]],
    safety_snapshots: list[dict[str, Any]],
    incidents: list[dict[str, Any]],
    zone_events: list[dict[str, Any]],
    sync_gaps: list[dict[str, Any]],
    baselines: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Purpose: Compile a structured shift safety report for supervisors.

    Inputs:
        period_start: ISO timestamp of report window start.
        period_end: ISO timestamp of report window end.
        readings: All readings in the window.
        safety_snapshots: MSI snapshots in the window.
        incidents: Incidents in the window.
        zone_events: Zone events in the window.
        sync_gaps: Offline sync gaps in the window.
        baselines: Current device baseline profiles.

    Outputs:
        MineGuard Shift Safety Report dictionary.
    """
    devices = sorted({r["device_id"] for r in readings})
    msi_values = [float(s["msi"]) for s in safety_snapshots if s.get("msi") is not None]

    per_device = _per_device_summary(readings, safety_snapshots, incidents, baselines)
    worst_incidents = sorted(incidents, key=lambda i: float(i.get("msi") or 100))[:10]

    return {
        "report_type": "MineGuard Shift Safety Report",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "period": {"start": period_start, "end": period_end},
        "summary": {
            "total_readings": len(readings),
            "active_devices": len(devices),
            "total_incidents": len(incidents),
            "zone_events": len(zone_events),
            "sync_gaps": len(sync_gaps),
            "avg_fleet_msi": round(sum(msi_values) / len(msi_values), 1) if msi_values else None,
            "min_msi": round(min(msi_values), 1) if msi_values else None,
            "max_msi": round(max(msi_values), 1) if msi_values else None,
            "pre_alert_count": sum(1 for s in safety_snapshots if s.get("pre_alert")),
            "firmware_alert_count": sum(1 for r in readings if r.get("alert")),
        },
        "devices": devices,
        "per_device": per_device,
        "incidents": worst_incidents,
        "zone_events": zone_events,
        "sync_gaps": sync_gaps,
        "recommendations": _recommendations(per_device, zone_events, sync_gaps),
    }


def _per_device_summary(
    readings: list[dict],
    snapshots: list[dict],
    incidents: list[dict],
    baselines: list[dict],
) -> list[dict[str, Any]]:
    """
    Purpose: Build per-vest statistics for the shift report.

    Inputs:
        readings, snapshots, incidents, baselines for the report window.

    Outputs:
        List of per-device summary dicts sorted by lowest min MSI.
    """
    baseline_map = {b["device_id"]: b for b in baselines}
    devices = sorted({r["device_id"] for r in readings})
    result = []

    for device in devices:
        dev_readings = [r for r in readings if r["device_id"] == device]
        dev_snaps = [s for s in snapshots if s["device_id"] == device]
        dev_incidents = [i for i in incidents if i["device_id"] == device]
        msi_vals = [float(s["msi"]) for s in dev_snaps if s.get("msi") is not None]
        baseline = baseline_map.get(device)

        result.append({
            "device_id": device,
            "reading_count": len(dev_readings),
            "incident_count": len(dev_incidents),
            "avg_msi": round(sum(msi_vals) / len(msi_vals), 1) if msi_vals else None,
            "min_msi": round(min(msi_vals), 1) if msi_vals else None,
            "max_msi": round(max(msi_vals), 1) if msi_vals else None,
            "baseline_msi": round(float(baseline["baseline_msi"]), 1) if baseline else None,
            "offline_readings": sum(1 for r in dev_readings if r.get("ingest_mode") != "live"),
        })

    result.sort(key=lambda d: d["min_msi"] if d["min_msi"] is not None else 100)
    return result


def _recommendations(
    per_device: list[dict],
    zone_events: list[dict],
    sync_gaps: list[dict],
) -> list[str]:
    """
    Purpose: Generate actionable supervisor recommendations from shift data.

    Inputs:
        per_device: Per-device summary list.
        zone_events: Zone events in window.
        sync_gaps: Sync gaps in window.

    Outputs:
        List of recommendation strings.
    """
    recs: list[str] = []

    low_msi = [d for d in per_device if d.get("min_msi") is not None and d["min_msi"] < 40]
    if low_msi:
        names = ", ".join(d["device_id"] for d in low_msi[:5])
        recs.append(f"Review safety protocols for vests with critical MSI dips: {names}")

    if zone_events:
        recs.append(
            f"{len(zone_events)} localized zone event(s) detected — "
            "investigate affected mine sections before next shift."
        )

    offline = [d for d in per_device if d.get("offline_readings", 0) > 0]
    if offline:
        recs.append(
            f"{len(offline)} vest(s) had offline/delayed telemetry — "
            "verify SD card sync and network coverage in those areas."
        )

    if sync_gaps:
        recs.append(
            f"{len(sync_gaps)} telemetry gap(s) reconciled — "
            "review blind-period timeline in incident log."
        )

    if not recs:
        recs.append("Shift completed within normal safety parameters. Continue standard monitoring.")

    return recs
