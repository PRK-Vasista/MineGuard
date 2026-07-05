/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

#include <DHT.h>
#include <DHT_U.h>

#define DHTPIN A3
#define DHTTYPE DHT22
DHT DHT_Sensor(DHTPIN, DHTTYPE);

float Humidity_Values=0.0;
float Temperature_Values=0.0;


void setup() {
  
  Serial.begin(115200);
  DHT_Sensor.begin();

}

void loop() {
  Humidity_Values=DHT_Sensor.readHumidity();
  Temperature_Values=DHT_Sensor.readTemperature();
  Serial.println(Humidity_Values);
  Serial.println(Temperature_Values);
  delay(1000);

}
