#include <Arduino.h>

// Pin definitions
#define PIN_PWM 6

void setup() {
    Serial.begin(115200);
    delay(200);

#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcAttach(PIN_PWM, 5000, 8);
#else
    ledcSetup(0, 5000, 8);
    ledcAttachPin(PIN_PWM, 0);
#endif
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
