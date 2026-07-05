/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * mq_calibration.h — MQ sensor Rs/R0 calibration and approximate PPM conversion
 *
 * Curve form:  PPM = A * pow(Rs/R0, B)
 * Constants are datasheet approximations — run CALIB AIR in clean air for accurate R0.
 * Re-calibrate after 24–48 h sensor burn-in in fresh air.
 */

#ifndef MQ_CALIBRATION_H
#define MQ_CALIBRATION_H

#include <Arduino.h>
#include <EEPROM.h>
#include <math.h>

#define MQ_VCC 5.0f
#define MQ_RL 10000.0f

#define EEPROM_MAGIC 0xCA
#define EEPROM_MAGIC_ADDR 0
#define EEPROM_R0_MQ2_ADDR 1
#define EEPROM_R0_MQ7_ADDR 5
#define EEPROM_R0_MQ135_ADDR 9
#define EEPROM_R0_MQ136_ADDR 13

#define CALIB_SAMPLE_MS 500
#define CALIB_DURATION_MS 60000

struct MqCurve {
  float a;
  float b;
};

// Datasheet / open-source approximations (indicative PPM — validate with test gas)
const MqCurve CURVE_MQ2 = {613.9f, -2.114f};    // LPG proxy for methane/smoke
const MqCurve CURVE_MQ7 = {99.042f, -1.518f};   // Carbon monoxide
const MqCurve CURVE_MQ135 = {102.2f, -2.473f};  // Air quality / NH3 proxy
const MqCurve CURVE_MQ136 = {30.0f, -2.1f};     // H2S approximate — calibrate with test gas

float r0Mq2 = 10000.0f;
float r0Mq7 = 10000.0f;
float r0Mq135 = 10000.0f;
float r0Mq136 = 10000.0f;

bool calibrating = false;
unsigned long calibStartMs = 0;
unsigned long lastCalibSampleMs = 0;
uint16_t calibCount = 0;
float calibSumMq2 = 0.0f;
float calibSumMq7 = 0.0f;
float calibSumMq135 = 0.0f;
float calibSumMq136 = 0.0f;

inline float mqAdcToRs(int adc) {
  if (adc <= 0) {
    adc = 1;
  }
  if (adc >= 1023) {
    adc = 1022;
  }
  float voltage = adc * (MQ_VCC / 1024.0f);
  return ((MQ_VCC * MQ_RL) / voltage) - MQ_RL;
}

inline float mqRatioToPpm(float rs, float r0, const MqCurve &curve) {
  if (r0 <= 0.0f || rs <= 0.0f) {
    return 0.0f;
  }
  float ratio = rs / r0;
  float ppm = curve.a * pow(ratio, curve.b);
  if (ppm < 0.0f) {
    ppm = 0.0f;
  }
  if (ppm > 100000.0f) {
    ppm = 100000.0f;
  }
  return ppm;
}

inline void mqLoadCalibration() {
  if (EEPROM.read(EEPROM_MAGIC_ADDR) != EEPROM_MAGIC) {
    return;
  }
  EEPROM.get(EEPROM_R0_MQ2_ADDR, r0Mq2);
  EEPROM.get(EEPROM_R0_MQ7_ADDR, r0Mq7);
  EEPROM.get(EEPROM_R0_MQ135_ADDR, r0Mq135);
  EEPROM.get(EEPROM_R0_MQ136_ADDR, r0Mq136);
}

inline void mqSaveCalibration() {
  EEPROM.write(EEPROM_MAGIC_ADDR, EEPROM_MAGIC);
  EEPROM.put(EEPROM_R0_MQ2_ADDR, r0Mq2);
  EEPROM.put(EEPROM_R0_MQ7_ADDR, r0Mq7);
  EEPROM.put(EEPROM_R0_MQ135_ADDR, r0Mq135);
  EEPROM.put(EEPROM_R0_MQ136_ADDR, r0Mq136);
}

inline void mqResetCalibration() {
  r0Mq2 = 10000.0f;
  r0Mq7 = 10000.0f;
  r0Mq135 = 10000.0f;
  r0Mq136 = 10000.0f;
  EEPROM.write(EEPROM_MAGIC_ADDR, 0);
}

inline void mqStartCalibration() {
  calibrating = true;
  calibStartMs = millis();
  lastCalibSampleMs = 0;
  calibCount = 0;
  calibSumMq2 = 0.0f;
  calibSumMq7 = 0.0f;
  calibSumMq135 = 0.0f;
  calibSumMq136 = 0.0f;
  Serial.println(F("# CALIB: keep vest in clean air for 60 seconds..."));
}

inline bool mqUpdateCalibration(int pinMq2, int pinMq7, int pinMq135, int pinMq136) {
  if (!calibrating) {
    return false;
  }

  unsigned long now = millis();
  if (now - calibStartMs >= CALIB_DURATION_MS) {
    if (calibCount == 0) {
      Serial.println(F("# CALIB FAILED: no samples"));
      calibrating = false;
      return false;
    }

    r0Mq2 = calibSumMq2 / calibCount;
    r0Mq7 = calibSumMq7 / calibCount;
    r0Mq135 = calibSumMq135 / calibCount;
    r0Mq136 = calibSumMq136 / calibCount;
    mqSaveCalibration();

    Serial.println(F("# CALIB OK — R0 saved to EEPROM"));
    Serial.print(F("R0 MQ2=")); Serial.println(r0Mq2, 1);
    Serial.print(F("R0 MQ7=")); Serial.println(r0Mq7, 1);
    Serial.print(F("R0 MQ135=")); Serial.println(r0Mq135, 1);
    Serial.print(F("R0 MQ136=")); Serial.println(r0Mq136, 1);

    calibrating = false;
    return false;
  }

  if (now - lastCalibSampleMs >= CALIB_SAMPLE_MS) {
    lastCalibSampleMs = now;
    calibSumMq2 += mqAdcToRs(analogRead(pinMq2));
    calibSumMq7 += mqAdcToRs(analogRead(pinMq7));
    calibSumMq135 += mqAdcToRs(analogRead(pinMq135));
    calibSumMq136 += mqAdcToRs(analogRead(pinMq136));
    calibCount++;

    if (calibCount % 10 == 0) {
      Serial.print(F("# CALIB progress: "));
      Serial.print((now - calibStartMs) / 1000);
      Serial.println(F("s / 60s"));
    }
  }

  return true;
}

inline void mqPrintCalibration() {
  Serial.println(F("--- R0 CALIBRATION ---"));
  Serial.print(F("MQ2=")); Serial.println(r0Mq2, 1);
  Serial.print(F("MQ7=")); Serial.println(r0Mq7, 1);
  Serial.print(F("MQ135=")); Serial.println(r0Mq135, 1);
  Serial.print(F("MQ136=")); Serial.println(r0Mq136, 1);
  Serial.print(F("EEPROM="));
  Serial.println(EEPROM.read(EEPROM_MAGIC_ADDR) == EEPROM_MAGIC ? F("saved") : F("defaults"));
}

#endif
