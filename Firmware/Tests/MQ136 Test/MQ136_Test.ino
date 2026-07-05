/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

/*
 * MQ136_Test.ino — Phase 1 test sketch for MQ-136 (H2S) on pin A4
 * Output: raw ADC value every second
 */
#define PIN_MQ136 A4

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MQ136, INPUT);
  Serial.println(F("# MQ-136 test on A4 — raw ADC"));
}

void loop() {
  Serial.println(analogRead(PIN_MQ136));
  delay(1000);
}
