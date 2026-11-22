/*
 * ESP32 chip information dump.
 *
 * Prints chip model, revision, CPU cores/features, main clock frequencies,
 * flash size/configuration, PSRAM size/speed, heap usage, application/IDF
 * version, reset reason and MAC addresses.
 */

#include <inttypes.h>
#include <stdio.h>

#include "sdkconfig.h"
#include "esp_chip_info.h"
#include "esp_system.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_mac.h"
#include "esp_app_desc.h"
#include "esp_idf_version.h"
#include "esp_clk_tree.h"
#if CONFIG_SPIRAM
#include "esp_psram.h"
#endif

static const char *chip_model_name(esp_chip_model_t model)
{
    switch (model) {
    case CHIP_ESP32:
        return "ESP32";
    case CHIP_ESP32S2:
        return "ESP32-S2";
    case CHIP_ESP32S3:
        return "ESP32-S3";
    default:
        return "unknown";
    }
}

static void print_features(uint32_t features)
{
    printf("features       :");
    if (features & CHIP_FEATURE_WIFI_BGN) printf(" WiFi(2.4GHz)");
    if (features & CHIP_FEATURE_BLE)      printf(" BLE");
    if (features & CHIP_FEATURE_BT)       printf(" BT-Classic");
    if (features & CHIP_FEATURE_IEEE802154) printf(" 802.15.4");
    if (features & CHIP_FEATURE_EMB_FLASH)  printf(" EmbeddedFlash");
    if (features & CHIP_FEATURE_EMB_PSRAM)  printf(" EmbeddedPSRAM");
    printf("\n");
}

static uint32_t clk_mhz(soc_module_clk_t src)
{
    uint32_t hz = 0;
    if (esp_clk_tree_src_get_freq_hz(src, ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED, &hz) != ESP_OK) {
        return 0;
    }
    return hz / 1000000;
}

static const char *reset_reason_name(esp_reset_reason_t reason)
{
    switch (reason) {
    case ESP_RST_UNKNOWN:   return "unknown";
    case ESP_RST_POWERON:   return "power-on";
    case ESP_RST_EXT:       return "external";
    case ESP_RST_SW:        return "software";
    case ESP_RST_PANIC:     return "panic";
    case ESP_RST_INT_WDT:   return "interrupt watchdog";
    case ESP_RST_TASK_WDT:  return "task watchdog";
    case ESP_RST_WDT:       return "other watchdog";
    case ESP_RST_DEEPSLEEP: return "deep sleep";
    case ESP_RST_BROWNOUT:  return "brownout";
    case ESP_RST_SDIO:      return "sdio";
    default:                return "?";
    }
}

void app_main(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);

    printf("\n===== ESP32 CHIP INFO =====\n");
    printf("chip model     : %s (model=%d)\n", chip_model_name(chip.model), (int)chip.model);
    printf("chip revision  : v%d.%d\n", chip.revision / 100, chip.revision % 100);
    printf("cpu cores      : %u\n", (unsigned)chip.cores);
    print_features(chip.features);

    printf("cpu frequency  : %" PRIu32 " MHz\n", clk_mhz(SOC_MOD_CLK_CPU));
    printf("apb frequency  : %" PRIu32 " MHz\n", clk_mhz(SOC_MOD_CLK_APB));
    printf("xtal frequency : %" PRIu32 " MHz\n", clk_mhz(SOC_MOD_CLK_XTAL));

    uint32_t flash_header = 0;
    uint32_t flash_physical = 0;
    esp_flash_get_size(NULL, &flash_header);
    esp_flash_get_physical_size(NULL, &flash_physical);
    printf("flash header   : %" PRIu32 " MB\n", flash_header / (1024U * 1024U));
    printf("flash physical : %" PRIu32 " MB\n", flash_physical / (1024U * 1024U));
    printf("flash config   : size=%s mode=%s freq=%s\n",
           CONFIG_ESPTOOLPY_FLASHSIZE, CONFIG_ESPTOOLPY_FLASHMODE, CONFIG_ESPTOOLPY_FLASHFREQ);

#if CONFIG_SPIRAM
    printf("psram size     : %u MB\n", (unsigned)(esp_psram_get_size() / (1024U * 1024U)));
#if CONFIG_SPIRAM_MODE_OCT
    printf("psram mode     : Octal\n");
#elif CONFIG_SPIRAM_MODE_QUAD
    printf("psram mode     : Quad\n");
#endif
#if CONFIG_SPIRAM_SPEED_80M
    printf("psram speed    : 80 MHz\n");
#elif CONFIG_SPIRAM_SPEED_40M
    printf("psram speed    : 40 MHz\n");
#endif
#endif

    printf("heap free      : %" PRIu32 " bytes\n", esp_get_free_heap_size());
    printf("heap min free  : %" PRIu32 " bytes\n", esp_get_minimum_free_heap_size());
    printf("int heap       : total %u, free %u, largest %u\n",
           (unsigned)heap_caps_get_total_size(MALLOC_CAP_INTERNAL),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL),
           (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL));
#if CONFIG_SPIRAM
    printf("psram heap     : total %u, free %u, largest %u\n",
           (unsigned)heap_caps_get_total_size(MALLOC_CAP_SPIRAM),
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_SPIRAM),
           (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM));
#endif

    const esp_app_desc_t *app = esp_app_get_description();
    printf("app name       : %s\n", app->project_name);
    printf("app version    : %s\n", app->version);
    printf("app built      : %s %s\n", app->date, app->time);
    printf("idf version    : %s\n", app->idf_ver);
    printf("idf runtime    : %s\n", esp_get_idf_version());
    printf("reset reason   : %s\n", reset_reason_name(esp_reset_reason()));

    uint8_t mac[6];
    if (esp_read_mac(mac, ESP_MAC_WIFI_STA) == ESP_OK) {
        printf("mac wifi sta   : " MACSTR "\n", MAC2STR(mac));
    }
    if (esp_read_mac(mac, ESP_MAC_BT) == ESP_OK) {
        printf("mac bt         : " MACSTR "\n", MAC2STR(mac));
    }
    if (esp_read_mac(mac, ESP_MAC_ETH) == ESP_OK) {
        printf("mac eth        : " MACSTR "\n", MAC2STR(mac));
    }

    printf("===========================\n");
}
