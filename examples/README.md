# Examples

统一布局：

- `specs/` — 入库的生成 spec（`project.json` 输入）。
- `esp-idf/<name>/` — 入库的 ESP-IDF 示例。
- `arduino/<name>/` — 入库的 Arduino 示例。
- `generated/<framework>/<name>/` — 本地生成的工程（gitignored，可由 spec 重新生成）。
- `micropython/` — MicroPython 工程（P1 总线/WS2812、P2 OLED/LCD/传感器驱动、P3
  WiFi/BLE 已实现；相机保留 IDF/Arduino。P1/P2 由 spec 生成，P3 为 curated 示例）。

同一 `<name>` 在三种框架下保持一致；差异只在源码入口与构建文件：
ESP-IDF 用 `CMakeLists.txt` + `sdkconfig.defaults`，Arduino 用 `.ino`，
MicroPython 未来用 `main.py`。

当前 `esp-idf/` 与 `arduino/` 都包含：`ble-gatt`、`camera-bringup`、
`chipinfo`、`meminfo`、`partition-table`、`webcamera`、`wifi-softap`、
`ws2812-orange`。Arduino BLE 使用核心自带的 Bluedroid（非 NimBLE）。

入库示例是人工维护的参考实现，codegen **不会**读取它们；
生成工程由 `esp32-agent generate <spec> -o examples/generated/<framework>/<name>` 产出。
