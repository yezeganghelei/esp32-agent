idf_component_register(
    SRCS "oled.c" "font5x7.c"
    INCLUDE_DIRS "include"
    REQUIRES driver esp_lcd
)
