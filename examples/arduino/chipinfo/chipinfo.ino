/*
 * ESP32-S3 chip information dump (Arduino-ESP32).
 *
 * Prints chip model/revision/cores/features, clocks, flash, PSRAM, heap,
 * application info, reset reason and MAC addresses.
 */

#include <Arduino.h>
#include <esp_app_desc.h>
#include <esp_chip_info.h>
#include <esp_flash.h>
#include <esp_mac.h>
#include <esp_system.h>

static void print_mac(const char *label, esp_mac_type_t type) {
    uint8_t mac[6];
    if (esp_read_mac(mac, type) == ESP_OK) {
        Serial.printf("%-18s %02X:%02X:%02X:%02X:%02X:%02X\n", label,
                      mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    } else {
        Serial.printf("%-18s unavailable\n", label);
    }
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("===== ESP32 CHIP INFO =====");

    esp_chip_info_t info;
    esp_chip_info(&info);
    Serial.printf("chip model         : %s (model=%d)\n", ESP.getChipModel(), info.model);
    Serial.printf("chip revision      : v%d.%d\n", info.revision / 100, info.revision % 100);
    Serial.printf("cpu cores          : %d\n", info.cores);
    Serial.printf("chip features      : 0x%08X\n", (unsigned)info.features);
    Serial.printf("cpu frequency      : %u MHz\n", getCpuFrequencyMhz());
    Serial.printf("apb frequency      : %u MHz\n", getApbFrequency() / 1000000U);
    Serial.printf("xtal frequency     : %u MHz\n", getXtalFrequencyMhz());
    Serial.printf("flash header       : %u MB\n", (unsigned)(ESP.getFlashChipSize() / (1024U * 1024U)));
    uint32_t physical = 0;
    if (esp_flash_get_physical_size(esp_flash_default_chip, &physical) == ESP_OK) {
        Serial.printf("flash physical     : %u MB\n", (unsigned)(physical / (1024U * 1024U)));
    }
    Serial.printf("psram size         : %u MB\n", (unsigned)(ESP.getPsramSize() / (1024U * 1024U)));
    Serial.printf("psram free         : %u bytes\n", (unsigned)ESP.getFreePsram());
    Serial.printf("heap total         : %u bytes\n", (unsigned)ESP.getHeapSize());
    Serial.printf("heap free          : %u bytes\n", (unsigned)ESP.getFreeHeap());
    Serial.printf("heap min free      : %u bytes\n", (unsigned)ESP.getMinFreeHeap());
    Serial.printf("heap max alloc     : %u bytes\n", (unsigned)ESP.getMaxAllocHeap());

    const esp_app_desc_t *app = esp_app_get_description();
    Serial.printf("app name           : %s\n", app->project_name);
    Serial.printf("app version        : %s\n", app->version);
    Serial.printf("app build          : %s %s\n", app->date, app->time);
    Serial.printf("idf version        : %s\n", app->idf_ver);
    Serial.printf("reset reason       : %d\n", (int)esp_reset_reason());

    print_mac("mac wifi sta       :", ESP_MAC_WIFI_STA);
    print_mac("mac wifi softap    :", ESP_MAC_WIFI_SOFTAP);
    print_mac("mac bluetooth      :", ESP_MAC_BT);

    Serial.println("===========================");
}

void loop() {
    delay(1000);
}
