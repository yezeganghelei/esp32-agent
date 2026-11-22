/*
 * ESP-IDF memory / flash self-check (ESP-IDF 5.x).
 *
 * Prints chip identity, flash size, PSRAM status, internal/external heap
 * statistics, then a live free-heap line every 2 seconds.
 */

#include <inttypes.h>
#include <stdio.h>

#include "esp_app_desc.h"
#include "esp_chip_info.h"
#include "esp_err.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_idf_version.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"

#if CONFIG_SPIRAM
#include "esp_psram.h"
#endif

static void print_size(const char *label, size_t bytes)
{
    printf("  %-22s %10u bytes  (%u KiB / %.2f MiB)\n",
           label,
           (unsigned)bytes,
           (unsigned)(bytes / 1024),
           (double)bytes / (1024.0 * 1024.0));
}

static void print_heap(const char *label, uint32_t caps)
{
    multi_heap_info_t info;
    heap_caps_get_info(&info, caps);

    printf("%s\n", label);
    print_size("total", info.total_free_bytes + info.total_allocated_bytes);
    print_size("free", info.total_free_bytes);
    print_size("min free", info.minimum_free_bytes);
    printf("  %-22s %10u bytes\n",
           "largest free block",
           (unsigned)info.largest_free_block);
}

void app_main(void)
{
    printf("\n===== ESP32 memory / flash report =====\n");

    esp_chip_info_t chip;
    esp_chip_info(&chip);
    printf("Target               : %s\n", CONFIG_IDF_TARGET);
    printf("Cores                : %d\n", chip.cores);
    printf("Silicon revision     : %d\n", chip.revision);
    printf("Feature bitmask      : 0x%08" PRIx32 "\n", (uint32_t)chip.features);
    printf("IDF version          : %s\n", esp_get_idf_version());

    const esp_app_desc_t *app = esp_app_get_description();
    printf("App                  : %s %s\n", app->project_name, app->version);
    printf("Reset reason         : %d\n", (int)esp_reset_reason());

    uint32_t flash_size = 0;
    esp_err_t err = esp_flash_get_size(NULL, &flash_size);
    if (err == ESP_OK) {
        print_size("Flash size", flash_size);
    } else {
        printf("Flash size           : unavailable (%s)\n", esp_err_to_name(err));
    }

#if CONFIG_SPIRAM
    printf("PSRAM initialized    : %s\n", esp_psram_is_initialized() ? "yes" : "no");
    size_t psram_size = esp_psram_get_size();
    if (psram_size > 0) {
        print_size("PSRAM size", psram_size);
    } else {
        printf("PSRAM size           : not detected\n");
    }
#else
    printf("PSRAM                : disabled in sdkconfig\n");
#endif

    print_heap("Internal heap (MALLOC_CAP_INTERNAL)", MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    print_heap("External heap (MALLOC_CAP_SPIRAM)", MALLOC_CAP_SPIRAM);

    printf("Overall free heap    : %" PRIu32 " bytes\n", esp_get_free_heap_size());
    printf("Overall min free     : %" PRIu32 " bytes\n", esp_get_minimum_free_heap_size());
    printf("=======================================\n");

    while (1) {
        printf("[live] free heap=%" PRIu32 " min=%" PRIu32 "\n",
               esp_get_free_heap_size(),
               esp_get_minimum_free_heap_size());
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
