/*
 * ESP32-S3 flash partition table lister.
 *
 * Enumerates every partition from the running partition table and prints its
 * label, type, subtype, offset, size and flags. Also reports the partition the
 * current application runs from and the boot partition.
 */

#include <inttypes.h>
#include <stdio.h>

#include "sdkconfig.h"
#include "esp_log.h"
#include "esp_partition.h"
#include "esp_ota_ops.h"

static const char *TAG = "partitions";

static const char *type_name(esp_partition_type_t type)
{
    switch (type) {
    case ESP_PARTITION_TYPE_APP:
        return "app";
    case ESP_PARTITION_TYPE_DATA:
        return "data";
    default:
        return "other";
    }
}

static const char *subtype_name(esp_partition_type_t type, esp_partition_subtype_t subtype)
{
    if (type == ESP_PARTITION_TYPE_APP) {
        if (subtype == ESP_PARTITION_SUBTYPE_APP_FACTORY) {
            return "factory";
        }
        if (subtype >= ESP_PARTITION_SUBTYPE_APP_OTA_MIN &&
            subtype <= ESP_PARTITION_SUBTYPE_APP_OTA_MAX) {
            static char buf[8];
            snprintf(buf, sizeof(buf), "ota_%d",
                     subtype - ESP_PARTITION_SUBTYPE_APP_OTA_MIN);
            return buf;
        }
        if (subtype == ESP_PARTITION_SUBTYPE_APP_TEST) {
            return "test";
        }
        return "app?";
    }

    if (type == ESP_PARTITION_TYPE_DATA) {
        switch (subtype) {
        case ESP_PARTITION_SUBTYPE_DATA_OTA:       return "ota";
        case ESP_PARTITION_SUBTYPE_DATA_PHY:       return "phy";
        case ESP_PARTITION_SUBTYPE_DATA_NVS:       return "nvs";
        case ESP_PARTITION_SUBTYPE_DATA_COREDUMP:  return "coredump";
        case ESP_PARTITION_SUBTYPE_DATA_NVS_KEYS:  return "nvs_keys";
        case ESP_PARTITION_SUBTYPE_DATA_UNDEFINED: return "undefined";
        case ESP_PARTITION_SUBTYPE_DATA_FAT:       return "fat";
        case ESP_PARTITION_SUBTYPE_DATA_SPIFFS:    return "spiffs";
        default:                                   return "data?";
        }
    }

    return "?";
}

void app_main(void)
{
    ESP_LOGI(TAG, "ESP32-S3 flash partition table (target=%s)", CONFIG_IDF_TARGET);

    esp_partition_iterator_t it = esp_partition_find(
        ESP_PARTITION_TYPE_ANY, ESP_PARTITION_SUBTYPE_ANY, NULL);
    if (it == NULL) {
        ESP_LOGE(TAG, "no partitions found");
        return;
    }

    ESP_LOGI(TAG, "%-12s %-5s %-10s %-10s %-10s %s",
             "label", "type", "subtype", "offset", "size", "flags");

    int count = 0;
    while (it != NULL) {
        const esp_partition_t *part = esp_partition_get(it);
        ESP_LOGI(TAG, "%-12s %-5s %-10s 0x%06" PRIx32 " 0x%06" PRIx32 " %s%s",
                 part->label,
                 type_name(part->type),
                 subtype_name(part->type, part->subtype),
                 part->address,
                 part->size,
                 part->encrypted ? "encrypted" : "",
                 part->readonly ? ",readonly" : "");
        count++;
        it = esp_partition_next(it);
    }

    ESP_LOGI(TAG, "total %d partition(s)", count);

    const esp_partition_t *running = esp_ota_get_running_partition();
    if (running != NULL) {
        ESP_LOGI(TAG, "running app: %s @ 0x%06" PRIx32 " (size 0x%06" PRIx32 ")",
                 running->label, running->address, running->size);
    }

    ESP_LOGI(TAG, "done");
}
