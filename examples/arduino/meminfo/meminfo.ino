/*
 * ESP32-S3 memory / flash self-check (Arduino-ESP32).
 * Prints heap/flash/PSRAM totals once, then a live heap line every 2 s.
 */

#include <Arduino.h>
#include <esp_heap_caps.h>

static void print_heap_caps(const char *label, uint32_t caps) {
    Serial.printf("%s: total=%u free=%u largest=%u min_free=%u\n", label,
                  (unsigned)heap_caps_get_total_size(caps),
                  (unsigned)heap_caps_get_free_size(caps),
                  (unsigned)heap_caps_get_largest_free_block(caps),
                  (unsigned)heap_caps_get_minimum_free_size(caps));
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("===== ESP32 memory / flash report =====");
    Serial.printf("target                 : %s\n", ESP.getChipModel());
    Serial.printf("flash size             : %u bytes (%.2f MiB)\n",
                  (unsigned)ESP.getFlashChipSize(),
                  ESP.getFlashChipSize() / 1048576.0);
    Serial.printf("PSRAM initialized      : %s\n", ESP.getPsramSize() ? "yes" : "no");
    Serial.printf("PSRAM size             : %u bytes (%.2f MiB)\n",
                  (unsigned)ESP.getPsramSize(), ESP.getPsramSize() / 1048576.0);
    Serial.printf("Overall free heap      : %u bytes\n", (unsigned)ESP.getFreeHeap());
    Serial.printf("Overall min free heap  : %u bytes\n", (unsigned)ESP.getMinFreeHeap());
    Serial.printf("Overall max alloc heap : %u bytes\n", (unsigned)ESP.getMaxAllocHeap());
    print_heap_caps("Internal heap (MALLOC_CAP_INTERNAL)", MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    print_heap_caps("External heap (MALLOC_CAP_SPIRAM)", MALLOC_CAP_SPIRAM);
    Serial.println("=======================================");
}

void loop() {
    delay(2000);
    Serial.printf("[live] free heap=%u min=%u\n",
                  (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMinFreeHeap());
}
