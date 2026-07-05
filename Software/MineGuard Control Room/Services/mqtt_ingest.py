"""
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.

MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.

Background MQTT subscriber for ESP32 vest telemetry.
"""

import logging
import threading
import time

import paho.mqtt.client as mqtt

from Config.settings import settings
from Core.parser import parse_mqtt_message
from Services.reading_hub import ReadingHub

logger = logging.getLogger(__name__)


class MqttIngestService:
    """Daemon service subscribing to vest MQTT topics."""

    def __init__(self, hub: ReadingHub) -> None:
        """
        Purpose: Bind service to a ReadingHub for publishing parsed readings.

        Inputs:
            hub: Shared ReadingHub instance.

        Outputs:
            None.
        """
        self.hub = hub
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._client: mqtt.Client | None = None
        self._connected = False

    @property
    def is_connected(self) -> bool:
        """
        Purpose: Report current MQTT broker connection state.

        Inputs:
            None.

        Outputs:
            True if connected to broker.
        """
        return self._connected

    def start(self) -> None:
        """
        Purpose: Start background MQTT ingest thread.

        Inputs:
            None.

        Outputs:
            None. No-op if already running.
        """
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="mqtt-ingest", daemon=True)
        self._thread.start()
        logger.info("MQTT ingest service started")

    def stop(self) -> None:
        """
        Purpose: Stop background thread and disconnect MQTT client.

        Inputs:
            None.

        Outputs:
            None.
        """
        self._stop.set()
        if self._client:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:
                logger.debug("MQTT disconnect during stop", exc_info=True)
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("MQTT ingest service stopped")

    def _run(self) -> None:
        """
        Purpose: Main loop with automatic reconnect on failure.

        Inputs:
            None.

        Outputs:
            None. Runs until stop() is called.
        """
        while not self._stop.is_set():
            try:
                self._connect_and_loop()
            except Exception:
                logger.exception("MQTT service error; retrying in 5s")
            if not self._stop.wait(5):
                continue
            break

    def _connect_and_loop(self) -> None:
        """
        Purpose: Connect to broker and block until disconnect or stop.

        Inputs:
            None.

        Outputs:
            None.
        """
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self._client = client

        if settings.mqtt_user:
            client.username_pw_set(settings.mqtt_user, settings.mqtt_password)

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message

        logger.info(
            "Connecting MQTT %s:%s topic=%s",
            settings.mqtt_broker,
            settings.mqtt_port,
            settings.mqtt_topic,
        )
        client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=60)
        client.loop_start()

        while not self._stop.is_set():
            time.sleep(0.5)

        client.loop_stop()
        client.disconnect()

    def _on_connect(self, client, userdata, flags, reason_code, properties=None) -> None:
        """
        Purpose: Handle MQTT connect; subscribe to configured topic.

        Inputs:
            client, userdata, flags, reason_code, properties: Paho MQTT callbacks.

        Outputs:
            None.
        """
        if reason_code == 0:
            self._connected = True
            client.subscribe(settings.mqtt_topic)
            logger.info("MQTT connected — subscribed to %s", settings.mqtt_topic)
        else:
            self._connected = False
            logger.error("MQTT connect failed: %s", reason_code)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None) -> None:
        """
        Purpose: Handle MQTT disconnect event.

        Inputs:
            Paho MQTT disconnect callback arguments.

        Outputs:
            None.
        """
        self._connected = False
        logger.warning("MQTT disconnected: %s", reason_code)

    def _on_message(self, client, userdata, msg) -> None:
        """
        Purpose: Parse incoming MQTT message and publish to hub.

        Inputs:
            msg: Paho MQTT message with topic and payload.

        Outputs:
            None.
        """
        reading = parse_mqtt_message(msg.topic, msg.payload)
        if reading is None:
            return
        try:
            self.hub.publish(reading)
        except Exception:
            logger.exception("Failed to ingest MQTT message from %s", msg.topic)
