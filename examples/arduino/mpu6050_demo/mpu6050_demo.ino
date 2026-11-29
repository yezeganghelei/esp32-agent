#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

// Pin definitions
#define PIN_MPU6050_SDA 8
#define PIN_MPU6050_SCL 9

Adafruit_MPU6050 mpu;

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_MPU6050_SDA, PIN_MPU6050_SCL);
    if (!mpu.begin(0x68)) {
    Serial.println("MPU6050 not found");
}
    Serial.println("Initialized");
}

void loop() {
    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);
    Serial.printf("MPU6050 ax=%.2f ay=%.2f az=%.2f\n", a.acceleration.x, a.acceleration.y, a.acceleration.z);
    delay(500);
}
