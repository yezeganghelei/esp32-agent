# Examples

这里只放**独立、可单独构建**的工程；每个目录都有自己的源码、`project.json`、
`README.md` 和构建入口。没有“必须依赖生成目录才能构建”的示例。

## 目录

- `esp-idf/<name>/` — ESP-IDF 工程（`CMakeLists.txt` + `sdkconfig.defaults`）。
- `esp-idf/components/` — 仅 ESP-IDF 共享组件（`oled_ssd1306`、`wifi_http`），不是示例工程。
- `arduino/<name>/` — Arduino CLI 工程（`<name>.ino` + `project.json`）。
- `micropython/<name>/` — MicroPython 工程（`main.py`，驱动放 `lib/`）。
- `esphome/<name>/` — ESPHome 工程（`<name>.yaml`）。
- `specs/` — 跨框架输入 spec，供 `esp32-agent generate` 作为可选脚手架使用。

## 当前数量

| 框架 | 工程数 |
|---|---:|
| ESP-IDF | 33 |
| Arduino | 31 |
| MicroPython | 18 |
| ESPHome | 8 |

`esp-idf` 中的 `lvgl-oled`、`lvgl-weather` 是 IDF-only 示例，没有 Arduino 对应版本；
其余同名 IDF 示例都有 Arduino 版本。

## 来源

16 个 batch spec（`adc_demo`、`gpio_demo`、`i2c_demo`、`ili9341_demo` 等）已经
**逐个迁移为正式工程**，不再以 `generated/` 作为示例来源。

后续生成新工程时，`-o/--output` 直接指向目标框架目录，例如：

```powershell
esp32-agent generate examples\specs\gpio_demo.json `
  -o examples\esp-idf\gpio_demo --framework espidf
```

不要生成到 `examples/generated/`，也不要在未 review 的情况下覆盖已有工程。

`specs/` 共 19 个输入 = 16 个 batch spec + 3 个 seed
（`ble-gatt-s3.json`、`camera-qvga.json`、`ssd1306-s3.json`）。

## 构建约定

- ESP-IDF：Docker `espressif/idf:release-v5.3`，项目目录挂载到 `/project`。
- Arduino：Arduino CLI，FQBN `esp32:esp32:esp32s3`。
- MicroPython：`mpremote` 复制 `main.py` 与 `lib/`。
- ESPHome：`esphome config` / `esphome compile`。

每个工程的 `README.md` 给出对应命令，`project.json` 给出板型、目标和引脚。
