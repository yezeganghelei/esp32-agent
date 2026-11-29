#include <stdio.h>
#include <string.h>

#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lvgl.h"
#include "oled.h"

static const char *TAG = "lvgl_oled";
static lv_disp_draw_buf_t s_draw_buf;
static lv_color_t s_draw_buf_mem[128 * 64];
static uint8_t s_fb[128 * 64 / 8];

static void flush_cb(lv_disp_drv_t *drv, const lv_area_t *area, lv_color_t *color_p)
{
    memset(s_fb, 0, sizeof(s_fb));
    int32_t w = area->x2 - area->x1 + 1;
    for (int32_t y = area->y1; y <= area->y2; ++y) {
        for (int32_t x = area->x1; x <= area->x2; ++x) {
            lv_color_t c = color_p[(y - area->y1) * w + (x - area->x1)];
            if (c.full > 127) {
                s_fb[(y / 8) * 128 + x] |= (uint8_t)(1 << (y % 8));
            }
        }
    }
    esp_lcd_panel_draw_bitmap(oled_panel(), 0, 0, 128, 64, s_fb);
    lv_disp_flush_ready(drv);
}

static void timer_cb(lv_timer_t *timer)
{
    static int count = 0;
    lv_obj_t *label = (lv_obj_t *)timer->user_data;
    ++count;
    lv_label_set_text_fmt(label, "Count: %d", count);
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());

    lv_init();
    lv_disp_draw_buf_init(&s_draw_buf, s_draw_buf_mem, NULL, 128 * 64);

    lv_disp_drv_t disp_drv;
    lv_disp_drv_init(&disp_drv);
    disp_drv.hor_res = 128;
    disp_drv.ver_res = 64;
    disp_drv.flush_cb = flush_cb;
    disp_drv.draw_buf = &s_draw_buf;
    disp_drv.full_refresh = 1;
    lv_disp_drv_register(&disp_drv);

    lv_obj_t *scr = lv_scr_act();
    lv_obj_set_style_bg_color(scr, lv_color_black(), 0);

    lv_obj_t *title = lv_label_create(scr);
    lv_label_set_text(title, "LVGL OLED");
    lv_obj_set_style_text_color(title, lv_color_white(), 0);
    lv_obj_align(title, LV_ALIGN_TOP_MID, 0, 0);

    lv_obj_t *count = lv_label_create(scr);
    lv_label_set_text(count, "Count: 0");
    lv_obj_set_style_text_color(count, lv_color_white(), 0);
    lv_obj_align(count, LV_ALIGN_CENTER, 0, 0);

    lv_obj_t *bar = lv_bar_create(scr);
    lv_obj_set_size(bar, 110, 8);
    lv_obj_align(bar, LV_ALIGN_BOTTOM_MID, 0, -2);
    lv_bar_set_range(bar, 0, 100);
    lv_bar_set_value(bar, 50, LV_ANIM_OFF);

    lv_timer_create(timer_cb, 1000, count);

    ESP_LOGI(TAG, "LVGL UI started on 128x64 SSD1306");
    while (true) {
        lv_tick_inc(5);
        lv_timer_handler();
        vTaskDelay(pdMS_TO_TICKS(5));
    }
}
