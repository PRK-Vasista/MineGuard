"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Background USB serial reader for lab and legacy vest connection.
"""

import logging
import threading
import time

import serial
from serial.serialutil import SerialException

from Config.settings import settings
from Core.models import VestReading
from Core.parser import parse_serial_line
from Services.reading_hub import ReadingHub

logger = logging.getLogger(__name__)


class SerialIngestService:
    """Daemon service reading vest telemetry over USB serial."""

    def __init__(self, hub: ReadingHub) -> None:
        """
        Purpose: Bind service to a ReadingHub.

        Inputs:
            hub: Shared ReadingHub instance.

        Outputs:
            None.
        """
        self.hub = hub
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._connected = False
        self._retry_delay = 2.0
        self._max_retry_delay = 30.0

    @property
    def is_connected(self) -> bool:
        """
        Purpose: Report whether serial port is currently open.

        Inputs:
            None.

        Outputs:
            True if connected.
        """
        return self._connected

    def start(self) -> None:
        """
        Purpose: Start background serial ingest thread.

        Inputs:
            None.

        Outputs:
            None.
        """
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="serial-ingest", daemon=True)
        self._thread.start()
        logger.info("Serial ingest service started on %s", settings.serial_port)

    def stop(self) -> None:
        """
        Purpose: Stop background thread.

        Inputs:
            None.

        Outputs:
            None.
        """
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self._connected = False
        logger.info("Serial ingest service stopped")

    def _run(self) -> None:
        """
        Purpose: Connect/reconnect loop with exponential backoff.

        Inputs:
            None.

        Outputs:
            None. Runs until stop().
        """
        while not self._stop.is_set():
            conn = None
            try:
                conn = serial.Serial(
                    port=settings.serial_port,
                    baudrate=settings.serial_baudrate,
                    timeout=1,
                )
                self._connected = True
                self._retry_delay = 2.0
                logger.info("Serial connected: %s @ %s", settings.serial_port, settings.serial_baudrate)
                self._read_loop(conn)
            except SerialException as exc:
                self._connected = False
                logger.error(
                    "Serial error on %s: %s — retry in %.0fs",
                    settings.serial_port,
                    exc,
                    self._retry_delay,
                )
            except Exception:
                self._connected = False
                logger.exception("Unexpected serial error — retry in %.0fs", self._retry_delay)
            finally:
                if conn and conn.is_open:
                    conn.close()
                self._connected = False

            if self._stop.wait(self._retry_delay):
                break
            self._retry_delay = min(self._retry_delay * 1.5, self._max_retry_delay)

    def _read_loop(self, conn: serial.Serial) -> None:
        """
        Purpose: Continuously read lines and publish parsed readings.

        Inputs:
            conn: Open pyserial connection.

        Outputs:
            None. Exits on serial error or stop signal.
        """
        while not self._stop.is_set():
            try:
                raw = conn.readline()
            except SerialException as exc:
                logger.error("Serial read failed: %s", exc)
                break

            if not raw:
                continue

            parsed = parse_serial_line(raw)
            if parsed is None:
                continue

            reading = VestReading.from_parsed_serial(parsed, settings.serial_device_id)
            try:
                self.hub.publish(reading)
            except Exception:
                logger.exception("Failed to ingest serial reading")
