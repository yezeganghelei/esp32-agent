# Examples

统一布局：

- `specs/` — 入库的生成 spec（`project.json` 输入）。
- `esp-idf/<name>/` — 入库的 ESP-IDF 示例。
- `arduino/<name>/` — 入库的 Arduino 示例。
- `generated/<framework>/<name>/` — 本地生成的工程（gitignored，可由 spec 重新生成）。
- `micropython/` — MicroPython 工程（P1 总线/WS2812、P2 OLED/LCD/传感器驱动、P3
  WiFi/BLE 已实现；相机保留 IDF/Arduino。P1/P2 由 spec 生成，P3 为 curated 示例）。
- `esphome/` — ESPHome YAML 示例（P1 总线/GPIO/WS2812 由 spec 生成，8/8
  `esphome config/compile` 通过；OLED/LCD/传感器为 P2，WiFi/BLE/相机为 P3）。

同一 `<name>` 在三种框架下保持一致；差异只在源码入口与构建文件：
ESP-IDF 用 `CMakeLists.txt` + `sdkconfig.defaults`，Arduino 用 `.ino`，
MicroPython 未来用 `main.py`。

当前 `esp-idf/` 与 `arduino/` 都包含：`ble-gatt`、`camera-bringup`、
`chipinfo`、`meminfo`、`partition-table`、`webcamera`、`wifi-softap`、
`ws2812-orange`。Arduino BLE 使用核心自带的 Bluedroid（非 NimBLE）。

## 计数与两类目录

- `generated/<framework>/<name>/`：同一批 **16 个 batch spec** 的输出，当前
  `espidf` / `arduino` / `micropython` 均为 **16/16/16**（gitignored）。
  - `generated/arduino` 是 **PlatformIO** 工程（`platformio.ini` + `src/main.cpp`），
    不是 curated `.ino`；`examples/arduino` 才是 Arduino CLI 示例。
  - `generated/micropython` 的 `touch_demo` 使用 `machine.TouchPad`。
- `examples/<framework>/`：人工 curated 应用示例，**不是** batch 输出：
  - `esp-idf` 17、`arduino` 15、`micropython` 2（`wifi-softap`、`ble-gatt`）。
  - Camera/Webcam 只保留 ESP-IDF/Arduino；MicroPython 标准固件无相机绑定。
- `specs/`：19 个输入 = 16 个 batch spec + 3 个 seed
  （`ble-gatt-s3.json`、`camera-qvga.json`、`ssd1306-s3.json`）。
  seed 用于 curated/手动工程，不计入 generated 的 16。

入库示例是人工维护的参考实现，codegen **不会**读取它们；
生成工程由 `esp32-agent generate <spec> -o examples/generated/<framework>/<name>` 产出。
