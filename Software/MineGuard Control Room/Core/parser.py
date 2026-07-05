"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Parse serial and MQTT telemetry into structured dictionaries.
"""

import json
import logging
import re
from typing import Any

from Core.exceptions import ParseError
from Core.models import VestReading

logger = logging.getLogger(__name__)

MQTT_DEVICE_PATTERN = re.compile(r"mining/vest/([^/]+)/telemetry")


def parse_serial_line(raw_line: bytes) -> dict[str, Any] | None:
    """
    Purpose: Parse a single serial line from vest firmware (v1, v2, or v3).

    Inputs:
        raw_line: Raw bytes from USB serial (115200 baud).

    Outputs:
        Parsed dictionary with format key, or None for comments/empty lines.
    """
    line = raw_line.decode("utf-8", errors="ignore").strip()
    if not line or line.startswith("#"):
        return None

    if "," in line:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 11:
            return _parse_v3(parts)
        if len(parts) >= 7:
            return _parse_v2(parts)
        logger.debug("Unrecognized comma format (%d fields)", len(parts))
        return None

    parts = line.split()
    if len(parts) >= 5:
        return {
            "mq135": float(parts[0]),
            "mq2": float(parts[1]),
            "mq7": float(parts[2]),
            "temp": float(parts[3]),
            "hum": float(parts[4]),
            "mq136": 0.0,
            "alert": 0,
            "format": "v1",
        }

    logger.debug("Unrecognized serial line: %s", line[:80])
    return None


def _parse_v3(parts: list[str]) -> dict[str, Any]:
    """
    Purpose: Parse v3 comma format (raw+ppm pairs + env + alert).

    Inputs:
        parts: At least 11 comma-separated string fields.

    Outputs:
        Dictionary with format v3 and all sensor fields.
    """
    return {
        "mq2_raw": int(float(parts[0])),
        "mq2_ppm": float(parts[1]),
        "mq7_raw": int(float(parts[2])),
        "mq7_ppm": float(parts[3]),
        "mq135_raw": int(float(parts[4])),
        "mq135_ppm": float(parts[5]),
        "mq136_raw": int(float(parts[6])),
        "mq136_ppm": float(parts[7]),
        "temp": float(parts[8]),
        "hum": float(parts[9]),
        "alert": int(float(parts[10])),
        "format": "v3",
    }


def _parse_v2(parts: list[str]) -> dict[str, Any]:
    """
    Purpose: Parse v2 comma format (7 raw fields).

    Inputs:
        parts: At least 7 comma-separated string fields.

    Outputs:
        Dictionary with format v2.
    """
    return {
        "mq2": float(parts[0]),
        "mq7": float(parts[1]),
        "mq135": float(parts[2]),
        "mq136": float(parts[3]),
        "temp": float(parts[4]),
        "hum": float(parts[5]),
        "alert": int(float(parts[6])),
        "format": "v2",
    }


def parse_mqtt_message(topic: str, payload: bytes) -> VestReading | None:
    """
    Purpose: Parse MQTT JSON telemetry into a VestReading.

    Inputs:
        topic: MQTT topic string (e.g. mining/vest/vest-001/telemetry).
        payload: UTF-8 JSON bytes from ESP32.

    Outputs:
        VestReading or None if payload is invalid.
    """
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        logger.warning("Invalid MQTT JSON on %s: %s", topic, exc)
        return None

    if not isinstance(data, dict):
        logger.warning("MQTT payload is not an object on %s", topic)
        return None

    match = MQTT_DEVICE_PATTERN.search(topic)
    topic_device_id = match.group(1) if match else None
    return VestReading.from_mqtt(data, topic_device_id)
