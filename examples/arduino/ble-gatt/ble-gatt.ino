/*
 * ESP32-S3 BLE GATT peripheral (Arduino-ESP32, Bluedroid).
 *
 * Device: ESP32-S3-BLE
 * Service: 0xFFE0, characteristic 0xFFE1 (read/write/notify)
 * Value: "Hello from ESP32-S3"
 *
 * Note: the ESP-IDF example uses NimBLE; this Arduino port uses the bundled
 * Bluedroid BLE stack (functionally equivalent for this GATT profile).
 */

#include <Arduino.h>
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

static const char *DEVICE_NAME = "ESP32-S3-BLE";
static const uint16_t SERVICE_UUID16 = 0xFFE0;
static const uint16_t CHAR_UUID16 = 0xFFE1;

static BLECharacteristic *g_char = nullptr;
static bool g_connected = false;

class ServerCallbacks : public BLEServerCallbacks {
    void onConnect(BLEServer *server) override {
        (void)server;
        g_connected = true;
        Serial.println("phone connected");
    }

    void onDisconnect(BLEServer *server) override {
        (void)server;
        g_connected = false;
        Serial.println("phone disconnected; advertising again");
        BLEDevice::startAdvertising();
    }
};

class CharCallbacks : public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *characteristic) override {
        String value = characteristic->getValue();
        Serial.printf("phone wrote: %s\n", value.c_str());
        characteristic->setValue("Hello from ESP32-S3");
    }
};

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("starting BLE GATT; service=0xFFE0 char=0xFFE1");
    BLEDevice::init(DEVICE_NAME);
    BLEServer *server = BLEDevice::createServer();
    server->setCallbacks(new ServerCallbacks());

    BLEService *service = server->createService(BLEUUID(SERVICE_UUID16));
    g_char = service->createCharacteristic(
        BLEUUID(CHAR_UUID16),
        BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE |
            BLECharacteristic::PROPERTY_NOTIFY);
    g_char->setValue("Hello from ESP32-S3");
    g_char->addDescriptor(new BLE2902());
    g_char->setCallbacks(new CharCallbacks());

    service->start();
    BLEAdvertising *advertising = BLEDevice::getAdvertising();
    advertising->addServiceUUID(BLEUUID(SERVICE_UUID16));
    advertising->setScanResponse(true);
    BLEDevice::startAdvertising();

    Serial.printf("BLE address %s\n", BLEDevice::getAddress().toString().c_str());
    Serial.printf("advertising as \"%s\"\n", DEVICE_NAME);
}

void loop() {
    (void)g_connected;
    delay(1000);
}
