/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * Vest_Main_V5.ino — ESP32 UART + MQTT bridge
 *
 * Pin map:
 *   A0-A4 sensors | D2 buzzer | D4 SD CS | D5 ESP32 RX | D6 ESP32 TX
 *
 * Includes Phase 2 (PPM), Phase 3 (SD), Phase 4 (ESP32 telemetry)
 * USB serial still outputs v3 format for debugging.
 *
 * Commands: Phase 3 + ESP STATUS
 */

#include <DHT.h>
#include <SPI.h>
#include "mq_calibration.h"
#include "sd_logger.h"
#include "esp32_link.h"

#define PIN_MQ135 A0
#define PIN_MQ2 A1
#define PIN_MQ7 A2
#define PIN_DHT A3
#define PIN_MQ136 A4
#define PIN_ALERT 2
#define DEVICE_ID "vest-001"

#define DHTTYPE DHT22
#define SAMPLE_INTERVAL_MS 1500
#define DHT_MAX_RETRIES 3
#define BUZZER_PULSE_MS 200

DHT dht(PIN_DHT, DHTTYPE);

float threshMq2Ppm = 500.0f;
float threshMq7Ppm = 35.0f;
float threshMq135Ppm = 150.0f;
float threshMq136Ppm = 10.0f;
float threshTempHigh = 40.0f;
float threshHumHigh = 90.0f;

int rawMq2 = 0;
int rawMq7 = 0;
int rawMq135 = 0;
int rawMq136 = 0;
float ppmMq2 = 0.0f;
float ppmMq7 = 0.0f;
float ppmMq135 = 0.0f;
float ppmMq136 = 0.0f;
float valTemp = 0.0f;
float valHum = 0.0f;

bool alertActive = false;
unsigned long lastSampleMs = 0;
unsigned long lastBuzzerToggleMs = 0;
bool buzzerOn = false;

String serialBuffer;

float readDhtTemperature() {
  for (int i = 0; i < DHT_MAX_RETRIES; i++) {
    float t = dht.readTemperature();
    if (!isnan(t)) {
      return t;
    }
    delay(200);
  }
  return NAN;
}

float readDhtHumidity() {
  for (int i = 0; i < DHT_MAX_RETRIES; i++) {
    float h = dht.readHumidity();
    if (!isnan(h)) {
      return h;
    }
    delay(200);
  }
  return NAN;
}

bool evaluateAlert() {
  if (ppmMq2 >= threshMq2Ppm) return true;
  if (ppmMq7 >= threshMq7Ppm) return true;
  if (ppmMq135 >= threshMq135Ppm) return true;
  if (ppmMq136 >= threshMq136Ppm) return true;
  if (!isnan(valTemp) && valTemp >= threshTempHigh) return true;
  if (!isnan(valHum) && valHum >= threshHumHigh) return true;
  return false;
}

void setBuzzer(bool on) {
  buzzerOn = on;
  digitalWrite(PIN_ALERT, on ? HIGH : LOW);
}

void updateBuzzer() {
  if (!alertActive) {
    setBuzzer(false);
    return;
  }

  unsigned long now = millis();
  if (now - lastBuzzerToggleMs >= BUZZER_PULSE_MS) {
    lastBuzzerToggleMs = now;
    setBuzzer(!buzzerOn);
  }
}

void readSensors() {
  rawMq2 = analogRead(PIN_MQ2);
  rawMq7 = analogRead(PIN_MQ7);
  rawMq135 = analogRead(PIN_MQ135);
  rawMq136 = analogRead(PIN_MQ136);

  ppmMq2 = mqRatioToPpm(mqAdcToRs(rawMq2), r0Mq2, CURVE_MQ2);
  ppmMq7 = mqRatioToPpm(mqAdcToRs(rawMq7), r0Mq7, CURVE_MQ7);
  ppmMq135 = mqRatioToPpm(mqAdcToRs(rawMq135), r0Mq135, CURVE_MQ135);
  ppmMq136 = mqRatioToPpm(mqAdcToRs(rawMq136), r0Mq136, CURVE_MQ136);

  valTemp = readDhtTemperature();
  valHum = readDhtHumidity();
}

void publishReading() {
  alertActive = evaluateAlert();

  Serial.print(rawMq2);
  Serial.print(',');
  Serial.print(ppmMq2, 1);
  Serial.print(',');
  Serial.print(rawMq7);
  Serial.print(',');
  Serial.print(ppmMq7, 1);
  Serial.print(',');
  Serial.print(rawMq135);
  Serial.print(',');
  Serial.print(ppmMq135, 1);
  Serial.print(',');
  Serial.print(rawMq136);
  Serial.print(',');
  Serial.print(ppmMq136, 1);
  Serial.print(',');
  Serial.print(isnan(valTemp) ? -1.0 : valTemp, 1);
  Serial.print(',');
  Serial.print(isnan(valHum) ? -1.0 : valHum, 1);
  Serial.print(',');
  Serial.println(alertActive ? 1 : 0);

  VestLogSample sample;
  sample.uptimeS = millis() / 1000UL;
  sample.mq2Raw = rawMq2;
  sample.mq2Ppm = ppmMq2;
  sample.mq7Raw = rawMq7;
  sample.mq7Ppm = ppmMq7;
  sample.mq135Raw = rawMq135;
  sample.mq135Ppm = ppmMq135;
  sample.mq136Raw = rawMq136;
  sample.mq136Ppm = ppmMq136;
  sample.tempC = valTemp;
  sample.humPct = valHum;
  sample.alert = alertActive;

  if (sdReady && !sdLogSample(sample)) {
    Serial.println(F("# SD write failed"));
  }

  if (!esp32SendTelemetry(sample, DEVICE_ID)) {
    Serial.println(F("# MQTT FAIL — SD backup active"));
  }
}

void printStatus() {
  Serial.println(F("--- VEST STATUS (v5) ---"));
  Serial.print(F("MQ2 raw=")); Serial.print(rawMq2);
  Serial.print(F(" ppm=")); Serial.println(ppmMq2, 1);
  Serial.print(F("MQ7 raw=")); Serial.print(rawMq7);
  Serial.print(F(" ppm=")); Serial.println(ppmMq7, 1);
  Serial.print(F("MQ135 raw=")); Serial.print(rawMq135);
  Serial.print(F(" ppm=")); Serial.println(ppmMq135, 1);
  Serial.print(F("MQ136 raw=")); Serial.print(rawMq136);
  Serial.print(F(" ppm=")); Serial.println(ppmMq136, 1);
  Serial.print(F("TEMP="));
  Serial.print(isnan(valTemp) ? -1 : valTemp, 1);
  Serial.print(F(" HUM="));
  Serial.println(isnan(valHum) ? -1 : valHum, 1);
  Serial.print(F("ALERT=")); Serial.println(alertActive ? F("YES") : F("NO"));
  Serial.println(F("--- PPM THRESHOLDS ---"));
  Serial.print(F("MQ2=")); Serial.println(threshMq2Ppm, 1);
  Serial.print(F("MQ7=")); Serial.println(threshMq7Ppm, 1);
  Serial.print(F("MQ135=")); Serial.println(threshMq135Ppm, 1);
  Serial.print(F("MQ136=")); Serial.println(threshMq136Ppm, 1);
  Serial.print(F("TEMP_HIGH=")); Serial.println(threshTempHigh, 1);
  Serial.print(F("HUM_HIGH=")); Serial.println(threshHumHigh, 1);
  mqPrintCalibration();
  sdPrintStatus();
  esp32PrintStatus();
}

void printHelp() {
  Serial.println(F("Commands:"));
  Serial.println(F("  HELP | STATUS | ESP STATUS"));
  Serial.println(F("  CALIB AIR | CALIB SHOW | CALIB RESET"));
  Serial.println(F("  THRESH MQ2 500  (PPM: MQ2|MQ7|MQ135|MQ136|TEMP|HUM)"));
  Serial.println(F("  SD STATUS | SD DUMP [n] | SD RESET"));
}

bool setThreshold(const String &name, float value) {
  if (name.equalsIgnoreCase("MQ2")) {
    threshMq2Ppm = value;
    return true;
  }
  if (name.equalsIgnoreCase("MQ7")) {
    threshMq7Ppm = value;
    return true;
  }
  if (name.equalsIgnoreCase("MQ135")) {
    threshMq135Ppm = value;
    return true;
  }
  if (name.equalsIgnoreCase("MQ136")) {
    threshMq136Ppm = value;
    return true;
  }
  if (name.equalsIgnoreCase("TEMP")) {
    threshTempHigh = value;
    return true;
  }
  if (name.equalsIgnoreCase("HUM")) {
    threshHumHigh = value;
    return true;
  }
  return false;
}

void handleSdCommand(const String &cmd) {
  if (cmd.equalsIgnoreCase("SD STATUS")) {
    sdPrintStatus();
    return;
  }

  if (cmd.startsWith("SD DUMP")) {
    uint8_t count = SD_DUMP_DEFAULT;
    int lastSpace = cmd.lastIndexOf(' ');
    if (lastSpace > 0) {
      int n = cmd.substring(lastSpace + 1).toInt();
      if (n > 0 && n <= 16) {
        count = (uint8_t)n;
      }
    }
    sdDumpLastLines(count);
    return;
  }

  if (cmd.equalsIgnoreCase("SD RESET")) {
    if (sdResetLog()) {
      Serial.println(F("OK SD log cleared"));
    } else {
      Serial.println(F("SD reset failed"));
    }
    return;
  }
}

void handleSerialCommand(const String &line) {
  String cmd = line;
  cmd.trim();
  if (cmd.length() == 0) {
    return;
  }

  if (cmd.equalsIgnoreCase("HELP")) {
    printHelp();
    return;
  }

  if (cmd.equalsIgnoreCase("STATUS")) {
    printStatus();
    return;
  }

  if (cmd.equalsIgnoreCase("ESP STATUS")) {
    if (esp32RequestStatus()) {
      Serial.println(esp32LastStat);
    } else {
      Serial.println(F("# ESP32 no response"));
    }
    esp32PrintStatus();
    return;
  }

  if (cmd.startsWith("SD ")) {
    handleSdCommand(cmd);
    return;
  }

  if (cmd.equalsIgnoreCase("CALIB AIR")) {
    mqStartCalibration();
    return;
  }

  if (cmd.equalsIgnoreCase("CALIB SHOW")) {
    mqPrintCalibration();
    return;
  }

  if (cmd.equalsIgnoreCase("CALIB RESET")) {
    mqResetCalibration();
    Serial.println(F("OK calibration reset to defaults"));
    return;
  }

  if (cmd.startsWith("THRESH ")) {
    int firstSpace = cmd.indexOf(' ');
    int secondSpace = cmd.indexOf(' ', firstSpace + 1);
    if (secondSpace < 0) {
      Serial.println(F("Usage: THRESH MQ2 500"));
      return;
    }
    String sensor = cmd.substring(firstSpace + 1, secondSpace);
    float value = cmd.substring(secondSpace + 1).toFloat();
    if (setThreshold(sensor, value)) {
      Serial.print(F("OK threshold "));
      Serial.print(sensor);
      Serial.print(F(" = "));
      Serial.println(value, 1);
    } else {
      Serial.println(F("Unknown sensor. Use MQ2, MQ7, MQ135, MQ136, TEMP, HUM"));
    }
    return;
  }

  Serial.println(F("Unknown command. Type HELP"));
}

void pollSerialCommands() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (serialBuffer.length() > 0) {
        handleSerialCommand(serialBuffer);
        serialBuffer = "";
      }
    } else {
      serialBuffer += c;
      if (serialBuffer.length() > 64) {
        serialBuffer = "";
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  mqLoadCalibration();
  esp32Init();

  pinMode(PIN_MQ135, INPUT);
  pinMode(PIN_MQ2, INPUT);
  pinMode(PIN_MQ7, INPUT);
  pinMode(PIN_MQ136, INPUT);
  pinMode(PIN_ALERT, OUTPUT);
  setBuzzer(false);

  Serial.println(F("# Vest_Main_V5 — sensors + SD + ESP32 MQTT"));
  if (sdInit()) {
    Serial.print(F("# SD ready — pending rows: "));
    Serial.println(sdPendingRows);
  } else {
    Serial.println(F("# SD init failed — logging disabled, vest continues"));
  }

  Serial.println(F("# ESP32 link on D5/D6 — flash Esp32_Mqtt_Bridge.ino"));
  printHelp();
  mqPrintCalibration();
}

void loop() {
  pollSerialCommands();
  esp32PollResponses();

  if (calibrating) {
    mqUpdateCalibration(PIN_MQ2, PIN_MQ7, PIN_MQ135, PIN_MQ136);
    return;
  }

  unsigned long now = millis();
  if (now - lastSampleMs >= SAMPLE_INTERVAL_MS) {
    lastSampleMs = now;
    readSensors();
    publishReading();
  }

  updateBuzzer();
}
