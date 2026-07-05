/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * esp32_link.h — UART link from Arduino UNO to ESP32 MQTT bridge
 *
 * Wiring:
 *   Arduino D5 (RX) <- ESP32 GPIO 17 (TX2)
 *   Arduino D6 (TX) -> ESP32 GPIO 16 (RX2)
 *   Common GND
 *
 * Protocol (115200 baud, newline-terminated):
 *   Arduino -> ESP32:  TEL:{json}
 *   Arduino -> ESP32:  PING
 *   ESP32 -> Arduino:  ACK | FAIL | STAT:wifi=1,mqtt=1,pub=42
 */

#ifndef ESP32_LINK_H
#define ESP32_LINK_H

#include <SoftwareSerial.h>
#include "sd_logger.h"

#define ESP32_RX_PIN 5
#define ESP32_TX_PIN 6
#define ESP32_ACK_TIMEOUT_MS 400

SoftwareSerial esp32Serial(ESP32_RX_PIN, ESP32_TX_PIN);

uint32_t esp32TxCount = 0;
uint32_t esp32AckCount = 0;
uint32_t esp32FailCount = 0;
String esp32LastStat = "";

inline void esp32Init() {
  esp32Serial.begin(115200);
}

inline void esp32PollResponses() {
  while (esp32Serial.available()) {
    String line = esp32Serial.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) {
      continue;
    }
    if (line == F("ACK")) {
      esp32AckCount++;
    } else if (line == F("FAIL")) {
      esp32FailCount++;
    } else if (line.startsWith(F("STAT:"))) {
      esp32LastStat = line;
    }
  }
}

inline void esp32SendPing() {
  esp32Serial.println(F("PING"));
}

inline bool esp32SendTelemetry(const VestLogSample &sample, const char *deviceId) {
  esp32Serial.print(F("TEL:{\"d\":\""));
  esp32Serial.print(deviceId);
  esp32Serial.print(F("\",\"t\":"));
  esp32Serial.print(sample.uptimeS);
  esp32Serial.print(F(",\"m2r\":"));
  esp32Serial.print(sample.mq2Raw);
  esp32Serial.print(F(",\"m2p\":"));
  esp32Serial.print(sample.mq2Ppm, 1);
  esp32Serial.print(F(",\"m7r\":"));
  esp32Serial.print(sample.mq7Raw);
  esp32Serial.print(F(",\"m7p\":"));
  esp32Serial.print(sample.mq7Ppm, 1);
  esp32Serial.print(F(",\"135r\":"));
  esp32Serial.print(sample.mq135Raw);
  esp32Serial.print(F(",\"135p\":"));
  esp32Serial.print(sample.mq135Ppm, 1);
  esp32Serial.print(F(",\"136r\":"));
  esp32Serial.print(sample.mq136Raw);
  esp32Serial.print(F(",\"136p\":"));
  esp32Serial.print(sample.mq136Ppm, 1);
  esp32Serial.print(F(",\"tc\":"));
  esp32Serial.print(isnan(sample.tempC) ? -1.0 : sample.tempC, 1);
  esp32Serial.print(F(",\"h\":"));
  esp32Serial.print(isnan(sample.humPct) ? -1.0 : sample.humPct, 1);
  esp32Serial.print(F(",\"a\":"));
  esp32Serial.print(sample.alert ? 1 : 0);
  esp32Serial.println(F("}"));

  esp32TxCount++;

  uint32_t ackBefore = esp32AckCount;
  uint32_t failBefore = esp32FailCount;
  unsigned long start = millis();

  while (millis() - start < ESP32_ACK_TIMEOUT_MS) {
    esp32PollResponses();
    if (esp32AckCount > ackBefore) {
      return true;
    }
    if (esp32FailCount > failBefore) {
      return false;
    }
  }

  return false;
}

inline bool esp32RequestStatus() {
  esp32LastStat = "";
  esp32SendPing();

  unsigned long start = millis();
  while (millis() - start < ESP32_ACK_TIMEOUT_MS) {
    esp32PollResponses();
    if (esp32LastStat.length() > 0) {
      return true;
    }
  }
  return false;
}

inline void esp32PrintStatus() {
  Serial.println(F("--- ESP32 LINK ---"));
  Serial.print(F("tx=")); Serial.println(esp32TxCount);
  Serial.print(F("ack=")); Serial.println(esp32AckCount);
  Serial.print(F("fail=")); Serial.println(esp32FailCount);
  if (esp32LastStat.length() > 0) {
    Serial.print(F("last_stat=")); Serial.println(esp32LastStat);
  }
}

#endif
