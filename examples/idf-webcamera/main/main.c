/*
 * ESP32-S3 webcam: OV2640 + SoftAP + MJPEG HTTP stream.
 *
 * Phone: join Wi-Fi "ESP32-S3-CAM" (password "12345678"), open
 * http://192.168.4.1
 *
 * Camera pins are the board profile's DVP wiring (ESP32-S3-EYE compatible).
 */

#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "nvs_flash.h"
#include "esp_http_server.h"
#include "esp_camera.h"
#include "driver/ledc.h"

static const char *TAG = "webcam";

#define AP_SSID "ESP32-S3-CAM"
#define AP_PASS "12345678"
#define AP_CHANNEL 6

#define CAM_PIN_PWDN  -1
#define CAM_PIN_RESET -1
#define CAM_PIN_XCLK  15
#define CAM_PIN_SIOD  4
#define CAM_PIN_SIOC  5
#define CAM_PIN_D7    16
#define CAM_PIN_D6    17
#define CAM_PIN_D5    18
#define CAM_PIN_D4    12
#define CAM_PIN_D3    10
#define CAM_PIN_D2    8
#define CAM_PIN_D1    9
#define CAM_PIN_D0    11
#define CAM_PIN_VSYNC 6
#define CAM_PIN_HREF  7
#define CAM_PIN_PCLK  13

/* Sensor orientation: set to 1 if the image is upside-down / mirrored. */
#define CAM_VFLIP   1
#define CAM_HMIRROR 0

static esp_err_t camera_start(void)
{
    camera_config_t config = {
        .pin_pwdn = CAM_PIN_PWDN,
        .pin_reset = CAM_PIN_RESET,
        .pin_xclk = CAM_PIN_XCLK,
        .pin_sccb_sda = CAM_PIN_SIOD,
        .pin_sccb_scl = CAM_PIN_SIOC,
        .pin_d7 = CAM_PIN_D7,
        .pin_d6 = CAM_PIN_D6,
        .pin_d5 = CAM_PIN_D5,
        .pin_d4 = CAM_PIN_D4,
        .pin_d3 = CAM_PIN_D3,
        .pin_d2 = CAM_PIN_D2,
        .pin_d1 = CAM_PIN_D1,
        .pin_d0 = CAM_PIN_D0,
        .pin_vsync = CAM_PIN_VSYNC,
        .pin_href = CAM_PIN_HREF,
        .pin_pclk = CAM_PIN_PCLK,
        .xclk_freq_hz = 20000000,
        .ledc_timer = LEDC_TIMER_0,
        .ledc_channel = LEDC_CHANNEL_0,
        .pixel_format = PIXFORMAT_JPEG,
        .frame_size = FRAMESIZE_VGA,
        .jpeg_quality = 12,
        .fb_count = 2,
        .fb_location = CAMERA_FB_IN_PSRAM,
        .grab_mode = CAMERA_GRAB_LATEST,
    };

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "esp_camera_init failed: 0x%x", err);
        return err;
    }
    sensor_t *sensor = esp_camera_sensor_get();
    if (sensor != NULL) {
        ESP_LOGI(TAG, "camera PID=0x%02x VER=0x%02x", sensor->id.PID, sensor->id.VER);
        sensor->set_vflip(sensor, CAM_VFLIP);
        sensor->set_hmirror(sensor, CAM_HMIRROR);
        ESP_LOGI(TAG, "orientation: vflip=%d hmirror=%d", CAM_VFLIP, CAM_HMIRROR);
    }
    return ESP_OK;
}

static esp_netif_t *softap_start(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_t *ap_netif = esp_netif_create_default_wifi_ap();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    wifi_config_t wifi_config = {
        .ap = {
            .ssid = AP_SSID,
            .ssid_len = strlen(AP_SSID),
            .channel = AP_CHANNEL,
            .password = AP_PASS,
            .max_connection = 4,
            .authmode = WIFI_AUTH_WPA2_PSK,
            .pmf_cfg = { .required = false },
        },
    };

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &wifi_config));
    ESP_ERROR_CHECK(esp_wifi_start());

    ESP_LOGI(TAG, "SoftAP \"%s\" password \"%s\" channel %d",
             AP_SSID, AP_PASS, AP_CHANNEL);
    return ap_netif;
}

static esp_err_t root_get(httpd_req_t *req)
{
    static const char page[] =
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>ESP32-S3 Webcam</title>"
        "<style>body{margin:0;background:#111;color:#eee;font-family:system-ui;"
        "text-align:center}img{max-width:100%;height:auto}h3{font-weight:500}"
        "a{color:#4ade80}</style></head><body>"
        "<h3>ESP32-S3 Webcam (OV2640)</h3>"
        "<img src=\"/stream\" alt=\"stream\">"
        "<p><a href=\"/capture\">single capture</a></p>"
        "</body></html>";

    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_send(req, page, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t capture_get(httpd_req_t *req)
{
    camera_fb_t *fb = esp_camera_fb_get();
    if (fb == NULL) {
        httpd_resp_send_500(req);
        return ESP_FAIL;
    }
    httpd_resp_set_type(req, "image/jpeg");
    httpd_resp_set_hdr(req, "Content-Disposition", "inline; filename=capture.jpg");
    esp_err_t res = httpd_resp_send(req, (const char *)fb->buf, fb->len);
    esp_camera_fb_return(fb);
    return res;
}

static esp_err_t stream_get(httpd_req_t *req)
{
    static const char *boundary = "frame";
    esp_err_t res = httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=frame");
    if (res != ESP_OK) {
        return res;
    }
    httpd_resp_set_hdr(req, "Cache-Control", "no-cache");

    while (true) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (fb == NULL) {
            ESP_LOGE(TAG, "stream: capture failed");
            break;
        }

        char header[80];
        int header_len = snprintf(header, sizeof(header),
                                  "--%s\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n",
                                  boundary, (unsigned)fb->len);

        res = httpd_resp_send_chunk(req, header, header_len);
        if (res == ESP_OK) {
            res = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);
        }
        if (res == ESP_OK) {
            res = httpd_resp_send_chunk(req, "\r\n", 2);
        }
        esp_camera_fb_return(fb);
        if (res != ESP_OK) {
            break;  // client went away
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    httpd_resp_send_chunk(req, NULL, 0);
    return ESP_OK;
}

static void http_start(void)
{
    httpd_handle_t server = NULL;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = 80;
    config.ctrl_port = 32768;

    ESP_ERROR_CHECK(httpd_start(&server, &config));

    const httpd_uri_t root = { .uri = "/", .method = HTTP_GET, .handler = root_get };
    const httpd_uri_t stream = { .uri = "/stream", .method = HTTP_GET, .handler = stream_get };
    const httpd_uri_t capture = { .uri = "/capture", .method = HTTP_GET, .handler = capture_get };

    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &root));
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &stream));
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &capture));
    ESP_LOGI(TAG, "HTTP server: http://192.168.4.1/  (stream: /stream)");
}

void app_main(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    if (camera_start() != ESP_OK) {
        ESP_LOGE(TAG, "camera not available; webcam disabled");
        return;
    }

    esp_netif_t *ap_netif = softap_start();
    esp_netif_ip_info_t ip_info;
    if (esp_netif_get_ip_info(ap_netif, &ip_info) == ESP_OK) {
        ESP_LOGI(TAG, "SoftAP IP: " IPSTR, IP2STR(&ip_info.ip));
    }

    http_start();

    while (true) {
        ESP_LOGI(TAG, "webcam running; join \"%s\" then open http://192.168.4.1/", AP_SSID);
        vTaskDelay(pdMS_TO_TICKS(10000));
    }
}
