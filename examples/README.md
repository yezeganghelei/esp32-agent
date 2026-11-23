# Examples

统一布局：

- `specs/` — 入库的生成 spec（`project.json` 输入）。
- `esp-idf/<name>/` — 入库的 ESP-IDF 示例。
- `arduino/<name>/` — 入库的 Arduino 示例。
- `generated/<framework>/<name>/` — 本地生成的工程（gitignored，可由 spec 重新生成）。
- `micropython/` — MicroPython 工程（P1 已支持 generate：GPIO/I2C/SPI/UART/PWM/ADC/1-Wire/WS2812；
  8/8 简单工程已在 COM5 真机运行通过，MicroPython v1.29.0；驱动、WiFi/BLE、相机为后续阶段）。

同一 `<name>` 在三种框架下保持一致；差异只在源码入口与构建文件：
ESP-IDF 用 `CMakeLists.txt` + `sdkconfig.defaults`，Arduino 用 `.ino`，
MicroPython 未来用 `main.py`。

当前 `esp-idf/` 与 `arduino/` 都包含：`ble-gatt`、`camera-bringup`、
`chipinfo`、`meminfo`、`partition-table`、`webcamera`、`wifi-softap`、
`ws2812-orange`。Arduino BLE 使用核心自带的 Bluedroid（非 NimBLE）。

入库示例是人工维护的参考实现，codegen **不会**读取它们；
生成工程由 `esp32-agent generate <spec> -o examples/generated/<framework>/<name>` 产出。
