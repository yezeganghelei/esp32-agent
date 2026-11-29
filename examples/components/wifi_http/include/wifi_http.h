#pragma once

#include <stddef.h>
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Connect ESP32-S3 station Wi-Fi and wait for an IP (timeout seconds). */
esp_err_t wifi_connect(const char *ssid, const char *password, int timeout_s);

/** HTTPS/HTTP GET; body is NUL-terminated in out; returns HTTP status or -1. */
int http_get(const char *url, char *out, size_t out_len);

/** Start SNTP and set the POSIX TZ (e.g. "CET-1CEST,M3.5.0,M10.5.0/3"). */
void time_sync(const char *tz);

#ifdef __cplusplus
}
#endif
