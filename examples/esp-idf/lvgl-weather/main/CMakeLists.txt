idf_component_register(SRCS "main.c" INCLUDE_DIRS "." REQUIRES oled_ssd1306 wifi_http lvgl esp_timer)
target_compile_definitions(${COMPONENT_LIB} PUBLIC LV_CONF_INCLUDE_SIMPLE)
