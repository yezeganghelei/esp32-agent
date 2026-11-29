#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"

// Pin definitions
#define PIN_MOSI 11
#define PIN_MISO 13
#define PIN_SCLK 12
#define PIN_CS 10

static esp_err_t spi_init(void) {
    spi_bus_config_t bus = {
        .mosi_io_num = PIN_MOSI,
        .miso_io_num = PIN_MISO,
        .sclk_io_num = PIN_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4096,
    };
    return spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO);
}

// Chip select: PIN_CS (drive it manually or via a device driver)

void app_main(void) {
    printf("Starting %s\n", "spi_demo");
    ESP_ERROR_CHECK(spi_init());
}
