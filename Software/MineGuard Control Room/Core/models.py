"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Normalized telemetry model for all ingest sources.
"""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


@dataclass
class VestReading:
    """Unified sensor reading from MQTT or serial ingest."""

    device_id: str
    source: str
    mq2_ppm: float
    mq7_ppm: float
    mq135_ppm: float
    mq136_ppm: float
    temp_c: float
    hum_pct: float
    alert: bool
    mq2_raw: int | None = None
    mq7_raw: int | None = None
    mq135_raw: int | None = None
    mq136_raw: int | None = None
    uptime_s: int | None = None
    format_version: str = "unknown"
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        """
        Purpose: Serialize reading for JSON API responses.

        Inputs:
            None.

        Outputs:
            Dictionary with ISO timestamp and integer alert flag.
        """
        data = asdict(self)
        data["recorded_at"] = self.recorded_at.isoformat()
        data["alert"] = int(self.alert)
        return data

    @classmethod
    def from_parsed_serial(cls, parsed: dict, device_id: str) -> "VestReading":
        """
        Purpose: Build a VestReading from parsed serial line data (v1/v2/v3).

        Inputs:
            parsed: Dictionary from Core.parser.parse_serial_line.
            device_id: Device identifier for USB-connected vest.

        Outputs:
            VestReading instance with normalized PPM and raw fields.
        """
        fmt = parsed.get("format", "unknown")
        if fmt == "v3":
            return cls(
                device_id=device_id,
                source="serial",
                format_version=fmt,
                mq2_raw=parsed["mq2_raw"],
                mq2_ppm=parsed["mq2_ppm"],
                mq7_raw=parsed["mq7_raw"],
                mq7_ppm=parsed["mq7_ppm"],
                mq135_raw=parsed["mq135_raw"],
                mq135_ppm=parsed["mq135_ppm"],
                mq136_raw=parsed["mq136_raw"],
                mq136_ppm=parsed["mq136_ppm"],
                temp_c=_safe_float(parsed["temp"]),
                hum_pct=_safe_float(parsed["hum"]),
                alert=bool(parsed["alert"]),
            )

        if fmt == "v2":
            return cls(
                device_id=device_id,
                source="serial",
                format_version=fmt,
                mq2_raw=int(parsed["mq2"]),
                mq2_ppm=float(parsed["mq2"]),
                mq7_raw=int(parsed["mq7"]),
                mq7_ppm=float(parsed["mq7"]),
                mq135_raw=int(parsed["mq135"]),
                mq135_ppm=float(parsed["mq135"]),
                mq136_raw=int(parsed["mq136"]),
                mq136_ppm=float(parsed["mq136"]),
                temp_c=_safe_float(parsed["temp"]),
                hum_pct=_safe_float(parsed["hum"]),
                alert=bool(parsed["alert"]),
            )

        return cls(
            device_id=device_id,
            source="serial",
            format_version=fmt,
            mq2_raw=int(parsed["mq2"]),
            mq2_ppm=float(parsed["mq2"]),
            mq7_raw=int(parsed["mq7"]),
            mq7_ppm=float(parsed["mq7"]),
            mq135_raw=int(parsed["mq135"]),
            mq135_ppm=float(parsed["mq135"]),
            mq136_raw=0,
            mq136_ppm=0.0,
            temp_c=_safe_float(parsed["temp"]),
            hum_pct=_safe_float(parsed["hum"]),
            alert=bool(parsed.get("alert", 0)),
        )

    @classmethod
    def from_mqtt(cls, payload: dict, topic_device_id: str | None = None) -> "VestReading":
        """
        Purpose: Build a VestReading from ESP32 MQTT JSON payload.

        Inputs:
            payload: Decoded JSON object from MQTT message.
            topic_device_id: Device ID extracted from topic, used as fallback.

        Outputs:
            VestReading with source set to mqtt.
        """
        device_id = payload.get("d") or topic_device_id or "unknown"
        return cls(
            device_id=str(device_id),
            source="mqtt",
            format_version="mqtt",
            uptime_s=_optional_int(payload.get("t")),
            mq2_raw=_optional_int(payload.get("m2r")),
            mq2_ppm=float(payload.get("m2p", 0)),
            mq7_raw=_optional_int(payload.get("m7r")),
            mq7_ppm=float(payload.get("m7p", 0)),
            mq135_raw=_optional_int(payload.get("135r")),
            mq135_ppm=float(payload.get("135p", 0)),
            mq136_raw=_optional_int(payload.get("136r")),
            mq136_ppm=float(payload.get("136p", 0)),
            temp_c=_safe_float(payload.get("tc", -1)),
            hum_pct=_safe_float(payload.get("h", -1)),
            alert=bool(int(payload.get("a", 0))),
        )


def _safe_float(value) -> float:
    """
    Purpose: Convert value to float; invalid or negative sensor errors become -1.

    Inputs:
        value: Raw numeric or string from firmware.

    Outputs:
        Float value, or -1.0 when invalid or sensor error marker.
    """
    try:
        v = float(value)
        return -1.0 if v < -0.5 else v
    except (TypeError, ValueError):
        return -1.0


def _optional_int(value) -> int | None:
    """
    Purpose: Convert value to integer when possible.

    Inputs:
        value: Raw value from payload.

    Outputs:
        Integer or None if conversion fails.
    """
    if value is None:
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None
