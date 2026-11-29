# wifi_http (shared example component)

Wi-Fi STA + HTTPS GET + SNTP helpers for the OLED weather/stock examples.

- `wifi_connect(ssid, password, timeout_s)`: STA connect, auto-reconnect.
- `http_get(url, buf, len)`: `esp_http_client` with the IDF certificate bundle.
- `time_sync(tz)`: SNTP + POSIX timezone.

Requires `esp_wifi esp_netif esp_event nvs_flash esp_http_client mbedtls`.
