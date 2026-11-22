/*
 * ESP32-S3 flash partition table dump (Arduino-ESP32).
 * Uses the active partition table from the Arduino board options.
 */

#include <Arduino.h>
#include <esp_ota_ops.h>
#include <esp_partition.h>

static const char *type_name(esp_partition_type_t type) {
    switch (type) {
        case ESP_PARTITION_TYPE_APP: return "app";
        case ESP_PARTITION_TYPE_DATA: return "data";
        case ESP_PARTITION_TYPE_BOOTLOADER: return "boot";
        case ESP_PARTITION_TYPE_PARTITION_TABLE: return "part";
        default: return "?";
    }
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.printf("ESP32-S3 flash partition table (target=%s)\n", ESP.getChipModel());
    Serial.println("label         type  subtype  offset     size       flags");

    esp_partition_iterator_t begin = esp_partition_find(
        ESP_PARTITION_TYPE_ANY, ESP_PARTITION_SUBTYPE_ANY, NULL);
    esp_partition_iterator_t it = begin;
    int count = 0;
    while (it != NULL) {
        const esp_partition_t *p = esp_partition_get(it);
        Serial.printf("%-13s %-5s 0x%02x     0x%06x   0x%06x   %s%s\n",
                      p->label, type_name(p->type), p->subtype,
                      (unsigned)p->address, (unsigned)p->size,
                      p->encrypted ? "E" : "-", p->readonly ? "R" : "-");
        it = esp_partition_next(it);
        ++count;
    }
    Serial.printf("total %d partition(s)\n", count);

    const esp_partition_t *running = esp_ota_get_running_partition();
    if (running != NULL) {
        Serial.printf("running app: %s @ 0x%06x (size 0x%06x)\n",
                      running->label, (unsigned)running->address, (unsigned)running->size);
    }
    Serial.println("done");
}

void loop() {
    delay(1000);
}
