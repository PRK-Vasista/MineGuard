/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

#define MQ_135 A0
#define MQ_2 A1
#define MQ_7 A2
#define Alert 2

float Ammonia_and_CO2_Values=0.0 ;
float Methane_and_Smoke_Values=0.0 ;
float CarbonMonoxide_Values=0.0 ;
float Result[3];

void setup() {
  Serial.begin(115200);
  pinMode(MQ_135, INPUT); //Ammonia_and_CO2_Values
  pinMode(MQ_2, INPUT);   //Methane_and_Smoke_Values
  pinMode(MQ_7, INPUT);   //CarbonMonoxide_Values

}

void loop() {
  Ammonia_and_CO2_Values=analogRead(MQ_135);
  Methane_and_Smoke_Values=analogRead(MQ_2);
  CarbonMonoxide_Values=analogRead(MQ_7);
  Result[0]=Ammonia_and_CO2_Values;
  Result[1]=Methane_and_Smoke_Values;
  Result[2]=CarbonMonoxide_Values;
  Serial.println(String(Result[0])+" "+String(Result[1])+" "+String(Result[2]));
  delay(1500);

}




