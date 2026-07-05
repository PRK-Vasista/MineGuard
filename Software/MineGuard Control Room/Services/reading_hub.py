"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Central telemetry bus — store readings and notify subscribers.
"""

import logging
import threading
from typing import Callable

from Core.database import Database
from Core.exceptions import DatabaseError
from Core.models import VestReading

logger = logging.getLogger(__name__)


class ReadingHub:
    """Publish-subscribe hub for normalized vest readings."""

    def __init__(self, database: Database | None = None) -> None:
        """
        Purpose: Initialize hub with database and empty subscriber list.

        Inputs:
            database: Optional Database instance; creates default if None.

        Outputs:
            None.
        """
        self.database = database or Database()
        self._lock = threading.Lock()
        self._subscribers: list[Callable[..., None]] = []

    def subscribe(self, callback: Callable[..., None]) -> None:
        """
        Purpose: Register a callback invoked after each stored reading.

        Inputs:
            callback: Callable(reading, reading_id) or callable(reading) for legacy.

        Outputs:
            None.
        """
        with self._lock:
            self._subscribers.append(callback)

    def publish(self, reading: VestReading) -> None:
        """
        Purpose: Store reading in database and notify all subscribers.

        Inputs:
            reading: Normalized telemetry from MQTT or serial ingest.

        Outputs:
            None. Logs errors; does not raise to callers on subscriber failure.

        Raises:
            DatabaseError: If database insert fails.
        """
        try:
            row_id = self.database.insert_reading(reading)
            logger.debug(
                "Stored reading #%s device=%s source=%s alert=%s",
                row_id,
                reading.device_id,
                reading.source,
                reading.alert,
            )
        except DatabaseError:
            logger.exception("Failed to store reading for %s", reading.device_id)
            raise

        with self._lock:
            subscribers = list(self._subscribers)

        for callback in subscribers:
            try:
                callback(reading, row_id)
            except TypeError:
                callback(reading)
            except Exception:
                logger.exception("Subscriber failed for device %s", reading.device_id)

        if reading.alert:
            logger.warning(
                "ALERT device=%s MQ2=%.1f MQ7=%.1f MQ136=%.1f T=%.1f",
                reading.device_id,
                reading.mq2_ppm,
                reading.mq7_ppm,
                reading.mq136_ppm,
                reading.temp_c,
            )
