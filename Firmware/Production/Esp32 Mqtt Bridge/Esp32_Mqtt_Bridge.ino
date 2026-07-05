/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * Esp32_Mqtt_Bridge.ino — Phase 4 MQTT bridge for coal miner vest
 *
 * Receives telemetry from Arduino UNO over UART, publishes to MQTT broker.
 *
 * Wiring to Arduino UNO:
 *   ESP32 GPIO 16 (RX2) <- Arduino D6 (TX)
 *   ESP32 GPIO 17 (TX2) -> Arduino D5 (RX)
 *   Common GND
 *
 * Setup:
 *   1. Copy secrets.h.example to secrets.h and edit Wi-Fi/MQTT settings
 *   2. Board: ESP32 Dev Module
 *   3. Install PubSubClient library (Nick O'Leary)
 *   4. Upload this sketch to ESP32
 *
 * MQTT topic (default): mining/vest/vest-001/telemetry
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include "secrets.h"

#define ARDUINO_RX 16
#define ARDUINO_TX 17
#define UART_BAUD 115200

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

uint32_t publishCount = 0;
String uartBuffer;

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  Serial.print(F("WiFi connecting to "));
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
    delay(500);
    Serial.print('.');
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print(F("WiFi OK: "));
    Serial.println(WiFi.localIP());
  } else {
    Serial.println(F("WiFi FAILED"));
  }
}

void connectMqtt() {
  if (!mqttClient.connected()) {
    Serial.print(F("MQTT connecting..."));
    bool ok;
    if (strlen(MQTT_USER) > 0) {
      ok = mqttClient.connect(DEVICE_ID, MQTT_USER, MQTT_PASSWORD);
    } else {
      ok = mqttClient.connect(DEVICE_ID);
    }

    if (ok) {
      Serial.println(F(" OK"));
    } else {
      Serial.print(F(" FAILED rc="));
      Serial.println(mqttClient.state());
    }
  }
}

bool publishTelemetry(const String &jsonPayload) {
  connectWiFi();
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  connectMqtt();

  if (!mqttClient.connected()) {
    return false;
  }

  bool ok = mqttClient.publish(MQTT_TOPIC, jsonPayload.c_str());
  if (ok) {
    publishCount++;
  }
  mqttClient.loop();
  return ok;
}

void replyStat() {
  Serial2.print(F("STAT:wifi="));
  Serial2.print(WiFi.status() == WL_CONNECTED ? 1 : 0);
  Serial2.print(F(",mqtt="));
  Serial2.print(mqttClient.connected() ? 1 : 0);
  Serial2.print(F(",pub="));
  Serial2.println(publishCount);
}

void handleArduinoLine(const String &line) {
  if (line == F("PING")) {
    replyStat();
    return;
  }

  if (line.startsWith(F("TEL:"))) {
    String payload = line.substring(4);
    if (publishTelemetry(payload)) {
      Serial2.println(F("ACK"));
      Serial.print(F("Published #"));
      Serial.print(publishCount);
      Serial.print(F(" -> "));
      Serial.println(MQTT_TOPIC);
    } else {
      Serial2.println(F("FAIL"));
      Serial.println(F("MQTT publish failed"));
    }
    return;
  }
}

void pollArduinoUart() {
  while (Serial2.available()) {
    char c = Serial2.read();
    if (c == '\n' || c == '\r') {
      if (uartBuffer.length() > 0) {
        handleArduinoLine(uartBuffer);
        uartBuffer = "";
      }
    } else {
      uartBuffer += c;
      if (uartBuffer.length() > 512) {
        uartBuffer = "";
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  Serial2.begin(UART_BAUD, SERIAL_8N1, ARDUINO_RX, ARDUINO_TX);

  Serial.println(F("# ESP32 MQTT Bridge starting"));
  connectWiFi();
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  connectMqtt();

  Serial.print(F("# Topic: "));
  Serial.println(MQTT_TOPIC);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }
  if (!mqttClient.connected()) {
    connectMqtt();
  }

  mqttClient.loop();
  pollArduinoUart();
}
