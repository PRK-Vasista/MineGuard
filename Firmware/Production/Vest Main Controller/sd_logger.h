/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * sd_logger.h — SD card CSV logging for offline vest data backup
 *
 * Wiring (SPI micro-SD module on Arduino UNO):
 *   CS  -> D4
 *   MOSI -> D11
 *   MISO -> D12
 *   SCK  -> D13
 *   VCC -> 5V (use 3.3V module; add level shifter if module is 3.3V-only)
 *   GND -> GND
 *
 * Log file: VESTLOG.CSV
 * Column synced=0 marks rows pending cloud upload (Phase 4).
 */

#ifndef SD_LOGGER_H
#define SD_LOGGER_H

#include <Arduino.h>
#include <SD.h>

#define SD_CS_PIN 4
#define SD_LOG_FILE "VESTLOG.CSV"
#define SD_MAX_FAILS 5
#define SD_DUMP_DEFAULT 5

struct VestLogSample {
  unsigned long uptimeS;
  int mq2Raw;
  float mq2Ppm;
  int mq7Raw;
  float mq7Ppm;
  int mq135Raw;
  float mq135Ppm;
  int mq136Raw;
  float mq136Ppm;
  float tempC;
  float humPct;
  bool alert;
};

bool sdReady = false;
uint32_t sdDataRows = 0;
uint32_t sdPendingRows = 0;
uint8_t sdFailCount = 0;

inline bool sdWriteHeader(File &file) {
  return file.println(
             F("uptime_s,mq2_raw,mq2_ppm,mq7_raw,mq7_ppm,mq135_raw,mq135_ppm,mq136_raw,mq136_ppm,temp_c,hum_pct,alert,synced")) > 0;
}

inline bool sdIsHeaderLine(const String &line) {
  return line.startsWith(F("uptime_s"));
}

inline bool sdCountDataRow(const String &line, bool &pending) {
  pending = false;
  if (line.length() == 0 || sdIsHeaderLine(line)) {
    return false;
  }

  int lastComma = line.lastIndexOf(',');
  if (lastComma >= 0 && line.substring(lastComma + 1) == F("0")) {
    pending = true;
  }
  return true;
}

inline void sdRefreshCounts() {
  sdDataRows = 0;
  sdPendingRows = 0;

  if (!sdReady) {
    return;
  }

  File file = SD.open(SD_LOG_FILE, FILE_READ);
  if (!file) {
    return;
  }

  while (file.available()) {
    String line = file.readStringUntil('\n');
    line.trim();
    bool pending = false;
    if (sdCountDataRow(line, pending)) {
      sdDataRows++;
      if (pending) {
        sdPendingRows++;
      }
    }
  }

  file.close();
}

inline bool sdInit() {
  pinMode(SD_CS_PIN, OUTPUT);
  digitalWrite(SD_CS_PIN, HIGH);

  if (!SD.begin(SD_CS_PIN)) {
    sdReady = false;
    return false;
  }

  sdReady = true;
  sdFailCount = 0;

  if (!SD.exists(SD_LOG_FILE)) {
    File file = SD.open(SD_LOG_FILE, FILE_WRITE);
    if (!file) {
      sdReady = false;
      return false;
    }
    if (!sdWriteHeader(file)) {
      file.close();
      sdReady = false;
      return false;
    }
    file.close();
  }

  sdRefreshCounts();
  return true;
}

inline bool sdLogSample(const VestLogSample &sample) {
  if (!sdReady) {
    return false;
  }

  File file = SD.open(SD_LOG_FILE, FILE_WRITE);
  if (!file) {
    sdFailCount++;
    if (sdFailCount >= SD_MAX_FAILS) {
      sdReady = false;
      Serial.println(F("# SD disabled after repeated write failures"));
    }
    return false;
  }

  file.print(sample.uptimeS);
  file.print(',');
  file.print(sample.mq2Raw);
  file.print(',');
  file.print(sample.mq2Ppm, 1);
  file.print(',');
  file.print(sample.mq7Raw);
  file.print(',');
  file.print(sample.mq7Ppm, 1);
  file.print(',');
  file.print(sample.mq135Raw);
  file.print(',');
  file.print(sample.mq135Ppm, 1);
  file.print(',');
  file.print(sample.mq136Raw);
  file.print(',');
  file.print(sample.mq136Ppm, 1);
  file.print(',');
  file.print(isnan(sample.tempC) ? -1.0 : sample.tempC, 1);
  file.print(',');
  file.print(isnan(sample.humPct) ? -1.0 : sample.humPct, 1);
  file.print(',');
  file.print(sample.alert ? 1 : 0);
  file.println(F(",0"));

  file.close();
  sdFailCount = 0;
  sdDataRows++;
  sdPendingRows++;
  return true;
}

inline void sdPrintStatus() {
  Serial.println(F("--- SD CARD ---"));
  Serial.print(F("ready="));
  Serial.println(sdReady ? F("YES") : F("NO"));
  Serial.print(F("file="));
  Serial.println(F(SD_LOG_FILE));
  Serial.print(F("data_rows="));
  Serial.println(sdDataRows);
  Serial.print(F("pending_upload="));
  Serial.println(sdPendingRows);
  if (sdReady && SD.exists(SD_LOG_FILE)) {
    File file = SD.open(SD_LOG_FILE, FILE_READ);
    if (file) {
      Serial.print(F("size_bytes="));
      Serial.println(file.size());
      file.close();
    }
  }
}

inline void sdDumpLastLines(uint8_t count) {
  if (!sdReady) {
    Serial.println(F("# SD not ready"));
    return;
  }

  File file = SD.open(SD_LOG_FILE, FILE_READ);
  if (!file) {
    Serial.println(F("# SD open failed"));
    return;
  }

  String lines[16];
  uint8_t maxLines = count > 16 ? 16 : count;
  uint8_t stored = 0;

  while (file.available()) {
    String line = file.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) {
      continue;
    }

    if (stored < maxLines) {
      lines[stored++] = line;
    } else {
      for (uint8_t i = 0; i < maxLines - 1; i++) {
        lines[i] = lines[i + 1];
      }
      lines[maxLines - 1] = line;
    }
  }

  file.close();
  Serial.println(F("--- SD DUMP ---"));
  for (uint8_t i = 0; i < stored; i++) {
    Serial.println(lines[i]);
  }
}

inline bool sdResetLog() {
  if (!sdReady) {
    return false;
  }

  SD.remove(SD_LOG_FILE);
  File file = SD.open(SD_LOG_FILE, FILE_WRITE);
  if (!file) {
    return false;
  }

  bool ok = sdWriteHeader(file);
  file.close();
  sdRefreshCounts();
  return ok;
}

#endif
