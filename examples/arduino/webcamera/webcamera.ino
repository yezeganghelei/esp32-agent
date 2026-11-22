/*
 * ESP32-S3 webcam: OV2640 + SoftAP + MJPEG HTTP (Arduino-ESP32).
 * SSID: ESP32-S3-CAM  password: 12345678
 * http://192.168.4.1/         HTML page
 * http://192.168.4.1/stream   MJPEG stream
 * http://192.168.4.1/capture  single JPEG
 */

#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>
#include "esp_camera.h"

#define PIN_PWDN -1
#define PIN_RESET -1
#define PIN_XCLK 15
#define PIN_SIOD 4
#define PIN_SIOC 5
#define PIN_D7 16
#define PIN_D6 17
#define PIN_D5 18
#define PIN_D4 12
#define PIN_D3 10
#define PIN_D2 8
#define PIN_D1 9
#define PIN_D0 11
#define PIN_VSYNC 6
#define PIN_HREF 7
#define PIN_PCLK 13

static const char *SSID = "ESP32-S3-CAM";
static const char *PASS = "12345678";
static const int CHANNEL = 6;

WebServer server(80);
static uint32_t last_log = 0;
static bool g_camera_ok = false;

static bool camera_start() {
    camera_config_t config = {};
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_pwdn = PIN_PWDN;
    config.pin_reset = PIN_RESET;
    config.pin_xclk = PIN_XCLK;
    config.pin_sccb_sda = PIN_SIOD;
    config.pin_sccb_scl = PIN_SIOC;
    config.pin_d7 = PIN_D7;
    config.pin_d6 = PIN_D6;
    config.pin_d5 = PIN_D5;
    config.pin_d4 = PIN_D4;
    config.pin_d3 = PIN_D3;
    config.pin_d2 = PIN_D2;
    config.pin_d1 = PIN_D1;
    config.pin_d0 = PIN_D0;
    config.pin_vsync = PIN_VSYNC;
    config.pin_href = PIN_HREF;
    config.pin_pclk = PIN_PCLK;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 12;
    config.fb_count = 2;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.grab_mode = CAMERA_GRAB_LATEST;

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        Serial.printf("camera init failed: 0x%x\n", err);
        return false;
    }

    sensor_t *sensor = esp_camera_sensor_get();
    if (sensor == nullptr) {
        Serial.println("camera sensor handle unavailable");
        return false;
    }
    sensor->set_vflip(sensor, 1);
    sensor->set_hmirror(sensor, 0);
    Serial.printf("camera PID=0x%02X VER=0x%02X\n", sensor->id.PID, sensor->id.VER);
    Serial.println("orientation: vflip=1 hmirror=0");
    return true;
}

static void handle_root() {
    String camera_block = g_camera_ok
        ? "<p><img src='/stream' style='max-width:100%;height:auto'></p>"
          "<p><a href='/capture'>single JPEG</a></p>"
        : "<p>camera unavailable (sensor not responding)</p>";
    String html =
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>ESP32-S3 Webcam</title></head><body>"
        "<h1>ESP32-S3 Webcam</h1>" + camera_block + "</body></html>";
    server.send(200, "text/html", html);
}

static void handle_capture() {
    if (!g_camera_ok) {
        server.send(503, "text/plain", "camera unavailable");
        return;
    }
    camera_fb_t *fb = esp_camera_fb_get();
    if (fb == nullptr) {
        server.send(500, "text/plain", "capture failed");
        return;
    }
    server.send_P(200, "image/jpeg", (const char *)fb->buf, fb->len);
    esp_camera_fb_return(fb);
}

static void handle_stream() {
    if (!g_camera_ok) {
        server.send(503, "text/plain", "camera unavailable");
        return;
    }
    WiFiClient client = server.client();
    client.println("HTTP/1.1 200 OK");
    client.println("Content-Type: multipart/x-mixed-replace; boundary=frame");
    client.println("Cache-Control: no-cache");
    client.println("Connection: close");
    client.println();

    while (client.connected()) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (fb == nullptr) {
            break;
        }
        client.printf("--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n",
                      (unsigned)fb->len);
        client.write(fb->buf, fb->len);
        client.print("\r\n");
        esp_camera_fb_return(fb);
        delay(50);
    }
    client.stop();
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("===== ESP32-S3 webcam (Arduino) =====");
    g_camera_ok = camera_start();
    if (!g_camera_ok) {
        Serial.println("warning: camera init failed; starting AP/HTTP without camera");
    }

    WiFi.mode(WIFI_AP);
    bool ok = WiFi.softAP(SSID, PASS, CHANNEL, 0, 4);
    Serial.printf("SoftAP \"%s\" password \"%s\" channel %d result=%s\n",
                  SSID, PASS, CHANNEL, ok ? "ok" : "fail");
    Serial.printf("SoftAP IP: %s\n", WiFi.softAPIP().toString().c_str());

    server.on("/", handle_root);
    server.on("/capture", HTTP_GET, handle_capture);
    server.on("/stream", HTTP_GET, handle_stream);
    server.onNotFound([]() { server.send(404, "text/plain", "not found"); });
    server.begin();
    Serial.println("HTTP server: http://192.168.4.1/  (stream: /stream)");
    Serial.println("webcam running; join \"ESP32-S3-CAM\" then open http://192.168.4.1/");
    last_log = millis();
}

void loop() {
    server.handleClient();
    if (millis() - last_log >= 10000) {
        last_log = millis();
        Serial.printf("webcam running; clients=%d free_heap=%u\n",
                      WiFi.softAPgetStationNum(), (unsigned)ESP.getFreeHeap());
    }
}
