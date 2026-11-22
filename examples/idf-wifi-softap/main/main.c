/*
 * ESP32-S3 Wi-Fi SoftAP example.
 *
 * The ESP32-S3 creates a 2.4 GHz Wi-Fi hotspot. Phones/laptops connect to it,
 * get an IP from the built-in DHCP server (192.168.4.x) and can open a small
 * HTTP page served by the chip at http://192.168.4.1.
 *
 * NOTE: This is SoftAP mode (the ESP32 is the access point). A "Wi-Fi station"
 * (STA) is the opposite: the ESP32 joins an existing router.
 */

#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "esp_http_server.h"
#include "nvs_flash.h"

#define WIFI_SSID      "ESP32-S3-AP"
#define WIFI_PASS      "12345678"
#define WIFI_CHANNEL   6
#define MAX_STA_CONN   4

static const char *TAG = "wifi_softap";

static void wifi_event_handler(void *arg, esp_event_base_t event_base,
                               int32_t event_id, void *event_data)
{
    (void)arg;

    if (event_base != WIFI_EVENT) {
        return;
    }

    switch (event_id) {
    case WIFI_EVENT_AP_STACONNECTED: {
        wifi_event_ap_staconnected_t *event = (wifi_event_ap_staconnected_t *)event_data;
        ESP_LOGI(TAG, "client connected: " MACSTR, MAC2STR(event->mac));
        break;
    }
    case WIFI_EVENT_AP_STADISCONNECTED: {
        wifi_event_ap_stadisconnected_t *event = (wifi_event_ap_stadisconnected_t *)event_data;
        ESP_LOGI(TAG, "client disconnected: " MACSTR, MAC2STR(event->mac));
        break;
    }
    default:
        break;
    }
}

static esp_netif_t *wifi_init_softap(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    esp_netif_t *ap_netif = esp_netif_create_default_wifi_ap();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    ESP_ERROR_CHECK(esp_event_handler_instance_register(
        WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL, NULL));

    wifi_config_t wifi_config = {
        .ap = {
            .ssid = WIFI_SSID,
            .ssid_len = strlen(WIFI_SSID),
            .channel = WIFI_CHANNEL,
            .password = WIFI_PASS,
            .max_connection = MAX_STA_CONN,
            .authmode = WIFI_AUTH_WPA2_PSK,
            .pmf_cfg = { .required = false },
        },
    };

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &wifi_config));
    ESP_ERROR_CHECK(esp_wifi_start());

    ESP_LOGI(TAG, "SoftAP started: SSID=\"%s\" password=\"%s\" channel=%d",
             WIFI_SSID, WIFI_PASS, WIFI_CHANNEL);

    return ap_netif;
}

static esp_err_t root_get_handler(httpd_req_t *req)
{
    static const char page[] =
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>ESP32-S3 SoftAP</title>"
        "<style>body{font-family:system-ui,Arial,sans-serif;margin:0;padding:24px;"
        "background:#0f172a;color:#e2e8f0}main{max-width:520px;margin:0 auto}"
        "h1{font-size:1.4rem}code{background:#1e293b;padding:2px 6px;border-radius:4px}"
        ".ok{color:#4ade80}</style></head><body><main>"
        "<h1>ESP32-S3 Wi-Fi SoftAP</h1>"
        "<p class=\"ok\">Your phone is connected to the ESP32-S3 hotspot.</p>"
        "<p>SSID: <code>ESP32-S3-AP</code></p>"
        "<p>This page is served by the ESP32-S3 at <code>http://192.168.4.1</code>.</p>"
        "<p>2.4 GHz &middot; WPA2-PSK &middot; built-in DHCP server</p>"
        "</main></body></html>";

    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_send(req, page, HTTPD_RESP_USE_STRLEN);
}

static const httpd_uri_t root_uri = {
    .uri = "/",
    .method = HTTP_GET,
    .handler = root_get_handler,
    .user_ctx = NULL,
};

static void start_http_server(void)
{
    httpd_handle_t server = NULL;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();

    ESP_ERROR_CHECK(httpd_start(&server, &config));
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &root_uri));
    ESP_LOGI(TAG, "HTTP server listening on http://192.168.4.1/");
}

void app_main(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    esp_netif_t *ap_netif = wifi_init_softap();

    esp_netif_ip_info_t ip_info;
    if (esp_netif_get_ip_info(ap_netif, &ip_info) == ESP_OK) {
        ESP_LOGI(TAG, "SoftAP IP: " IPSTR, IP2STR(&ip_info.ip));
    }

    start_http_server();

    while (1) {
        wifi_config_t ap_cfg = {0};
        wifi_sta_list_t sta_list = {0};
        uint8_t primary = 0;
        wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;

        esp_wifi_get_config(WIFI_IF_AP, &ap_cfg);
        esp_wifi_get_channel(&primary, &second);
        esp_wifi_ap_get_sta_list(&sta_list);

        ESP_LOGI(TAG, "AP ssid=\"%.*s\" ch=%d clients=%d",
                 (int)ap_cfg.ap.ssid_len, (char *)ap_cfg.ap.ssid,
                 primary, sta_list.num);
        vTaskDelay(pdMS_TO_TICKS(10000));
    }
}
