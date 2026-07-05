"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Application configuration loaded from environment variables.
"""

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
except ImportError:
    pass

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RUNTIME_DIR = PROJECT_ROOT / "Data" / "Runtime"


def _env_bool(name: str, default: bool = False) -> bool:
    """
    Purpose: Parse a boolean environment variable.

    Inputs:
        name: Environment variable name.
        default: Value when variable is unset.

    Outputs:
        True if value is one of 1, true, yes, on (case-insensitive); else default.
    """
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: Path = Path(os.getenv("LOG_FILE", str(DEFAULT_RUNTIME_DIR / "mineguard.log")))
    database_path: Path = Path(os.getenv("DATABASE_PATH", str(DEFAULT_RUNTIME_DIR / "mineguard.db")))

    mqtt_enabled: bool = _env_bool("MQTT_ENABLED", True)
    mqtt_broker: str = os.getenv("MQTT_BROKER", "localhost")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_topic: str = os.getenv("MQTT_TOPIC", "mining/vest/+/telemetry")
    mqtt_user: str = os.getenv("MQTT_USER", "")
    mqtt_password: str = os.getenv("MQTT_PASSWORD", "")

    serial_enabled: bool = _env_bool("SERIAL_ENABLED", False)
    serial_port: str = os.getenv("SERIAL_PORT", "COM4")
    serial_baudrate: int = int(os.getenv("SERIAL_BAUDRATE", "115200"))
    serial_device_id: str = os.getenv("SERIAL_DEVICE_ID", "vest-usb")

    flask_host: str = os.getenv("FLASK_HOST", "0.0.0.0")
    flask_port: int = int(os.getenv("FLASK_PORT", "8080"))
    flask_debug: bool = _env_bool("FLASK_DEBUG", False)

    def ensure_directories(self) -> None:
        """
        Purpose: Create runtime directories for logs and database if missing.

        Inputs:
            None (uses instance paths).

        Outputs:
            None.
        """
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
