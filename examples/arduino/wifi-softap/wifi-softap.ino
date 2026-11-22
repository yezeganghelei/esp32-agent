/*
 * ESP32-S3 Wi-Fi SoftAP + HTTP server (Arduino-ESP32).
 * SSID: ESP32-S3-AP  password: 12345678  channel: 6
 */

#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>

static const char *SSID = "ESP32-S3-AP";
static const char *PASS = "12345678";
static const int CHANNEL = 6;

WebServer server(80);
static uint32_t last_log = 0;

static void handle_root() {
    String html =
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>ESP32-S3 SoftAP</title></head><body>"
        "<h1>ESP32-S3 SoftAP</h1><p>Wi-Fi: <b>ESP32-S3-AP</b> / 12345678</p>"
        "<p>This page is served from 192.168.4.1.</p></body></html>";
    server.send(200, "text/html", html);
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("===== ESP32-S3 Wi-Fi SoftAP =====");
    WiFi.mode(WIFI_AP);
    bool ok = WiFi.softAP(SSID, PASS, CHANNEL, 0, 4);
    Serial.printf("SoftAP started: SSID=\"%s\" password=\"%s\" channel=%d result=%s\n",
                  SSID, PASS, CHANNEL, ok ? "ok" : "fail");
    Serial.printf("SoftAP IP: %s\n", WiFi.softAPIP().toString().c_str());

    server.on("/", handle_root);
    server.onNotFound([]() { server.send(404, "text/plain", "not found"); });
    server.begin();
    Serial.println("HTTP server listening on http://192.168.4.1/");
    last_log = millis();
}

void loop() {
    server.handleClient();
    if (millis() - last_log >= 10000) {
        last_log = millis();
        Serial.printf("AP ssid=\"%s\" ch=%d clients=%d\n",
                      SSID, CHANNEL, WiFi.softAPgetStationNum());
    }
}
