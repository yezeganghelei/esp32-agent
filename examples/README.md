# Examples

This directory contains only **standalone, individually buildable** projects; each
directory has its own source, `project.json`, `README.md`, and build entry point.
No example requires a generated directory in order to build.

## Layout

- `esp-idf/<name>/` — ESP-IDF project (`CMakeLists.txt` + `sdkconfig.defaults`).
- `esp-idf/components/` — ESP-IDF shared components only (`oled_ssd1306`, `wifi_http`), not example projects.
- `arduino/<name>/` — Arduino CLI project (`<name>.ino` + `project.json`).
- `micropython/<name>/` — MicroPython project (`main.py`, drivers in `lib/`).
- `esphome/<name>/` — ESPHome project (`<name>.yaml`).
- `specs/` — cross-framework input specs, used by `esp32-agent generate` as an optional scaffold.

## Current counts

| Framework | Projects |
|---|---:|
| ESP-IDF | 33 |
| Arduino | 31 |
| MicroPython | 18 |
| ESPHome | 12 |

`lvgl-oled` and `lvgl-weather` under `esp-idf` are IDF-only examples with no Arduino
counterpart; all other same-named IDF examples have an Arduino version.

## Origin

The 16 batch specs (`adc_demo`, `gpio_demo`, `i2c_demo`, `ili9341_demo`, etc.) have
**each been migrated to a formal project**; `generated/` is no longer used as an example source.

When generating a new project, point `-o/--output` directly at the target framework directory, e.g.:

```powershell
esp32-agent generate examples\specs\gpio_demo.json `
  -o examples\esp-idf\gpio_demo --framework espidf
```

Do not generate into `examples/generated/`, and do not overwrite an existing project without review.

`specs/` contains 19 inputs = 16 batch specs + 3 seeds
(`ble-gatt-s3.json`, `camera-qvga.json`, `ssd1306-s3.json`).

## Build conventions

- ESP-IDF: Docker `espressif/idf:release-v5.3`, project directory mounted at `/project`.
- Arduino: Arduino CLI, FQBN `esp32:esp32:esp32s3`.
- MicroPython: `mpremote` copies `main.py` and `lib/`.
- ESPHome: `esphome config` / `esphome compile`.

Each project's `README.md` gives the corresponding commands; `project.json` gives the board, target, and pins.
