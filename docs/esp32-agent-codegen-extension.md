# ESP32-Agent Codegen 扩展方案

> 版本：v0.2（方案稿）  
> 日期：2026-11-22  
> 范围：扩展 `src/esp32_agent/codegen/`，支持更多外设/设备，并修复“未知协议静默降级为 GPIO”的问题。  
> 原则：保持确定性生成；未知需求必须显式拒绝或回退，不能生成看似正确但实际错误的代码。

---

## 一、背景与目标

### 1.1 现状

`codegen/` 是规则 + 字符串模板，支持：

- GPIO 输出/输入
- I2C
- SPI
- UART
- PWM
- ADC
- 1-Wire

输出：

- Arduino：`platformio.ini` + `src/main.cpp`
- ESP-IDF：`CMakeLists.txt` + `main/main.c` + `sdkconfig.defaults`

### 1.2 问题

用户需求不在支持列表时，当前行为是**静默降级**：

```python
PinAssignment(48, "WS2812_DATA", "ws2812", "WS2812", "output")
```

`categorize()` 不认识 `ws2812`，但 `direction=output`，于是归到 `gpio_output`，生成：

```cpp
pinMode(PIN_WS2812_DATA, OUTPUT);
digitalWrite(PIN_WS2812_DATA, LOW);
```

这不是 WS2812 驱动，且没有警告。

### 1.3 目标

1. **能力边界显式化**：支持什么、不支持什么，一目了然。
2. **未知需求安全失败**：默认拒绝；可选生成带 TODO 的脚手架。
3. **设备生成器可插拔**：新增外设不改主流程。
4. **生成结果可验证**：每个生成器有 golden test 与编译测试。
5. **保持现有接口**：`ProjectSpec` + `Chip` + `{path: content}` 不变或向后兼容。

---

## 二、目标架构

```
ProjectSpec + Chip
        │
        ▼
 capability check
   ├─ 支持 → 选择生成器
   └─ 不支持
        ├─ strict（默认）：报错 UNSUPPORTED_DEVICE
        └─ scaffold：生成引脚/TODO/参考，明确标记未实现
        │
        ▼
 DeviceGenerator[]
   ├─ matches(device)
   ├─ dependencies(framework)
   ├─ arduino(ctx) -> CodeFragment
   └─ espidf(ctx) -> CodeFragment
        │
        ▼
 fragment merge
   ├─ includes / globals / setup / loop / init
   ├─ platformio lib_deps
   ├─ idf_component.yml deps
   └─ sdkconfig
        │
        ▼
 framework renderer
   ├─ arduino -> platformio.ini + src/main.cpp
   └─ espidf  -> CMakeLists + main/main.c + sdkconfig.defaults
        │
        ▼
 GeneratedProject { files, warnings, references, dependencies }
```

---

## 三、数据模型

### 3.1 DeviceSpec

```python
@dataclass
class DeviceSpec:
    kind: str                 # ws2812, ssd1306, st7789, bme280, ...
    protocol_bus: str         # gpio, i2c, spi, uart, pwm, adc, onewire, ...
    device: str               # human-readable name
    pins: Dict[str, int]      # {"data": 48}, {"sda": 8, "scl": 9}
    params: Dict[str, Any]    # {"color": [255,165,0]}, {"address": "0x3C"}
    notes: str = ""
```

### 3.2 GenerationContext

```python
@dataclass
class GenerationContext:
    spec: ProjectSpec
    chip: Chip
    device: DeviceSpec
    symbols: Dict[str, str]   # role -> PIN_* macro
    framework: str            # arduino | espidf
```

### 3.3 CodeFragment

```python
@dataclass
class CodeFragment:
    includes: List[str]
    globals: List[str]
    setup: List[str]
    loop: List[str]
    init_functions: List[str]
    platformio_libs: List[str]
    idf_components: List[str]
    sdkconfig: List[str]
    warnings: List[str]
    references: List[str]
```

### 3.4 GeneratedProject

```python
@dataclass
class GeneratedProject:
    files: Dict[str, str]
    warnings: List[str]
    references: List[str]
    dependencies: Dict[str, List[str]]
```

`generate_project()` 可先保留返回 `Dict[str, str]` 的兼容接口，新增 `generate_project_result()` 返回完整对象。

---

## 四、生成器接口

```python
class DeviceGenerator(Protocol):
    kind: str

    def matches(self, device: DeviceSpec) -> bool: ...
    def dependencies(self, framework: str) -> Dependencies: ...
    def arduino(self, ctx: GenerationContext) -> CodeFragment: ...
    def espidf(self, ctx: GenerationContext) -> CodeFragment: ...
    def references(self) -> List[str]: ...
```

注册表：

```python
GENERATORS: List[DeviceGenerator] = [
    Ws2812Generator(),
    Ssd1306Generator(),
    St7789Generator(),
    Bme280Generator(),
    ...
]

def select_generator(device: DeviceSpec) -> Optional[DeviceGenerator]:
    for gen in GENERATORS:
        if gen.matches(device):
            return gen
    return None
```

---

## 五、能力矩阵与优先级

| 层级 | 设备/能力 | 生成方式 | 优先级 |
|------|-----------|----------|:---:|
| T0 | 未知协议防护 | capability check + 拒绝/回退 | P0 |
| T1 | WS2812 / NeoPixel | Arduino `neopixelWrite`；IDF `espressif/led_strip` | P1 |
| T1 | SSD1306 / SH1106 OLED | Arduino `Adafruit_SSD1306`；IDF `esp_lcd` 或组件 | P1 |
| T1 | ST7789 / ILI9341 TFT | Arduino `TFT_eSPI`/`Adafruit`；IDF `esp_lcd` | P2 |
| T1 | BME280 / BMP280 | Arduino `Adafruit_BME280`；IDF 组件 | P2 |
| T1 | MPU6050 | Arduino `Adafruit_MPU6050`；IDF 组件 | P2 |
| T1 | DS18B20 | 已有 1-Wire 对象，补读数示例 | P2 |
| T2 | CAN/TWAI | IDF `twai`；Arduino 库 | P3 |
| T2 | DAC | IDF `dac`；Arduino `dacWrite` | P3 |
| T2 | Touch | IDF `touch`；Arduino `touchRead` | P3 |
| T2 | Deep sleep / RTC | IDF `esp_sleep`；Arduino `esp_sleep` | P3 |
| T2 | SD / SPIFFS / LittleFS | Arduino `SD`/`SPIFFS`；IDF `esp_vfs_fat` | P3 |
| T3 | LVGL | 只给初始化与移植骨架 | P4 |
| T3 | Camera / Audio | 只给初始化与参考 | P4 |

---

## 六、未知需求处理

### 6.1 strict（默认）

```bash
esp32-agent generate spec.json -o out
```

遇到未知 `kind` / `protocol_bus`：

```
ERROR: unsupported device kind 'ws2812'
  pin: GPIO48
  supported: gpio, i2c, spi, uart, pwm, adc, onewire, ws2812, ssd1306, ...
  try: esp32-agent generate ... --allow-unsupported
```

退出码非 0，不生成误导代码。

### 6.2 scaffold（显式回退）

```bash
esp32-agent generate spec.json -o out --allow-unsupported
```

生成：

- 引脚宏
- `// TODO: implement WS2812 driver`
- 参考文档/技能链接
- 不生成 GPIO 拉低等错误逻辑

`GeneratedProject.warnings` 明确标记：

```
unsupported device 'ws2812': scaffold generated, driver not implemented
```

### 6.3 绝不静默

`categorize()` 不再把未知 `protocol_bus` 归到 `gpio_output`。未知协议必须走 capability check。

---

## 七、示例：WS2812 生成器

### 7.1 Arduino

```cpp
#include <Arduino.h>
#define PIN_WS2812_DATA 48
#define WS2812_COLOR_R 255
#define WS2812_COLOR_G 165
#define WS2812_COLOR_B 0

void setup() {
    Serial.begin(115200);
    neopixelWrite(PIN_WS2812_DATA, WS2812_COLOR_R, WS2812_COLOR_G, WS2812_COLOR_B);
    Serial.printf("WS2812 orange RGB(%d,%d,%d)\n", ...);
}
```

### 7.2 ESP-IDF

`main/idf_component.yml`：

```yaml
dependencies:
  espressif/led_strip: "^2.5.0"
```

`main/main.c`：

```c
led_strip_config_t strip_config = {
    .strip_gpio_num = PIN_WS2812_DATA,
    .max_leds = 1,
    .led_pixel_format = LED_PIXEL_FORMAT_GRB,
    .led_model = LED_MODEL_WS2812,
};
led_strip_rmt_config_t rmt_config = {
    .clk_src = RMT_CLK_SRC_DEFAULT,
    .resolution_hz = 10 * 1000 * 1000,
};
led_strip_new_rmt_device(&strip_config, &rmt_config, &strip);
led_strip_set_pixel(strip, 0, 255, 165, 0);
led_strip_refresh(strip);
```

### 7.3 参数

```json
{
  "kind": "ws2812",
  "protocol_bus": "gpio",
  "device": "WS2812",
  "pins": {"data": 48},
  "params": {"color": [255, 165, 0], "leds": 1}
}
```

---

## 八、合并与渲染规则

1. **去重**：includes、组件依赖、sdkconfig 以集合合并。
2. **顺序**：引脚宏 → 全局对象 → init 函数 → setup/app_main → loop。
3. **命名**：`PIN_<ROLE>`；多设备时加 `<KIND>_` 前缀，避免冲突。
4. **错误**：片段冲突（同一引脚被两个生成器占用）→ 警告/错误。
5. **依赖**：
   - Arduino：`platformio.ini` 的 `lib_deps`
   - IDF：`main/idf_component.yml`
6. **可读性**：生成注释标明来源生成器与参考文档。

---

## 九、CLI 与行为

```bash
# 默认严格
esp32-agent generate spec.json -o out

# 显式允许脚手架
esp32-agent generate spec.json -o out --allow-unsupported

# 只看能力判断
esp32-agent generate spec.json --dry-run --json
```

`--json` 输出：

```json
{
  "files": ["src/main.cpp", "platformio.ini"],
  "warnings": ["unsupported device 'ws2812': scaffold only"],
  "references": ["skills/.../esp32-addressable-leds/SKILL.md"],
  "dependencies": {"arduino": [], "espidf": ["espressif/led_strip ^2.5.0"]}
}
```

---

## 十、测试与 CI

### 10.1 单元测试

- `tests/test_codegen_capabilities.py`
  - 未知协议必须报错/警告，绝不生成 GPIO 输出。
- 每个生成器一个 golden test：
  - `tests/test_codegen_ws2812.py`
  - `tests/test_codegen_ssd1306.py`
  - ...
- 片段合并测试：多设备、去重、冲突。

### 10.2 编译测试

| 框架 | 工具 | 覆盖 |
|------|------|------|
| Arduino | `arduino-cli compile` | WS2812、SSD1306 等 |
| ESP-IDF | Docker `espressif/idf` | WS2812、SSD1306 等 |

CI 矩阵：至少 `esp32s3` + 一个 RISC-V 目标。

### 10.3 负例

- 未知 `kind` → 非 0 退出。
- 未知 `protocol_bus` → 不生成 GPIO。
- 引脚冲突 → 报错。
- 缺少必需 pin → 报错。

---

## 十一、分阶段实施

| 阶段 | 内容 | 验收 |
|------|------|------|
| P0 | capability check + 未知协议拒绝/回退 + 测试 | 不再生成错误的 GPIO 代码 |
| P1 | `DeviceGenerator` 接口 + registry + WS2812 | Arduino/IDF 均能编译，LED 橙色 |
| P2 | SSD1306 + ST7789 + BME280 + MPU6050 | 每个生成器有 golden + 编译测试 |
| P3 | CAN/DAC/Touch/Deep sleep/SD | 至少单目标编译通过 |
| P4 | LVGL/摄像头/音频骨架 + CI 矩阵 | 文档与参考齐全 |

---

## 十二、风险与对策

| 风险 | 对策 |
|------|------|
| Arduino/IDF API 版本漂移 | 固定 core/IDF 版本；CI 编译矩阵 |
| 第三方组件版本变化 | 锁定版本；生成 `idf_component.yml` |
| 板级引脚差异 | board profile + 用户显式指定 |
| 生成器冲突/重复初始化 | 片段去重与冲突检测 |
| 静默回归 | golden tests + 负例 |
| 代码膨胀 | 只生成显式请求的设备 |

---

## 十三、验收标准

1. 未知 `kind`/`protocol_bus` **绝不**生成 GPIO 输出。
2. `generate` 默认严格模式，退出码非 0 并给出支持列表。
3. `--allow-unsupported` 只生成脚手架 + TODO + 参考。
4. WS2812 Arduino/IDF 生成代码均可编译。
5. 每个 T1 生成器有 golden test + 编译测试。
6. `--json` 输出包含 warnings / references / dependencies。

---

## 十四、结论

> 先把“能力边界 + 未知协议防护”做好，再逐个增加生成器。  
> 不要继续扩大“看似支持、实际错误”的静默回退；这是比新增外设更高的优先级。

当前最该做的是 **P0 + P1**：capability guard、生成器接口、WS2812 模板与编译测试。

---

## 十五、实施状态（2026-11-21）

### 15.1 P0：能力边界与未知协议防护（已完成）

实现：

- `codegen/kinds.py`：`RAW_BUSES`、`DEVICE_KINDS`、别名归一。
- `codegen/capabilities.py`：
  - `find_unsupported()`
  - `UnsupportedCapabilityError`
  - `supported_capabilities()`
- `generate_project_result(spec, chip, allow_unsupported=False)`
- CLI `generate --allow-unsupported`。

行为：

- 未知 `protocol_bus` / `kind` 默认拒绝，退出码 1，并列出支持项。
- `--allow-unsupported` 生成：
  - 引脚定义
  - `// TODO: unsupported capabilities`
  - warning
  - 不再生成错误的 `digitalWrite`。

测试：

- `tests/test_codegen_capabilities.py`
  - 未知协议拒绝
  - scaffold 不产生 GPIO fallback
  - WS2812 Arduino/IDF
- `tests/test_cli.py`
  - 未知协议被拒绝
  - `--allow-unsupported` 生成脚手架

### 15.2 P1：生成器接口 + WS2812（已完成）

实现：

- `codegen/fragment.py`：`CodeFragment`、`GenerationContext`、`GeneratedProject`
- `codegen/generators/base.py`：`DeviceGenerator`
- `codegen/generators/__init__.py`：注册表、`collect_devices()`
- `codegen/generators/ws2812.py`
- Arduino/ESP-IDF 渲染器接入 fragments、lib_deps、idf_component.yml。

WS2812 生成结果：

Arduino：

```cpp
neopixelWrite(PIN_WS2812_DATA, 255, 165, 0);
```

ESP-IDF：

- `#include "led_strip.h"`
- `ws2812_init()` 使用 `led_strip_new_rmt_device`
- `main/idf_component.yml` 添加 `espressif/led_strip: ^2.5.0`

编译验证：

| 框架 | 结果 |
|------|------|
| Arduino CLI | 314,502 bytes（23%），通过 |
| ESP-IDF 5.3 Docker | `codegen_ws2812.bin` 0x36a20，通过 |

### 15.3 P2：显示/传感器生成器（已完成）

实现：

| 生成器 | Arduino | ESP-IDF |
|--------|---------|---------|
| `ssd1306` / `sh1106` | Adafruit_SSD1306 完整初始化 | `esp_lcd` + `esp_lcd_panel_ssd1306` 完整初始化 |
| `st7789` / `ili9341` | Adafruit_ST7789 完整初始化 | `esp_lcd` + `esp_lcd_panel_st7789` 完整初始化 |
| `bme280` / `bmp280` | Adafruit_BME280 初始化 + 读数 | `espressif/bme280` + `i2c_bus` 初始化 + 读数 |
| `mpu6050` | Adafruit_MPU6050 初始化 + 读数 | 原生 I2C 初始化 + 加速度读取 |

Arduino 编译验证（ESP32-S3，16MB/8MB）：

| 生成器 | 大小 | 结果 |
|--------|-----:|------|
| SSD1306 | 354,018 bytes（27%） | 通过 |
| ST7789 | 354,738 bytes（27%） | 通过 |
| BME280 | 348,762 bytes（26%） | 通过 |
| MPU6050 | 347,874 bytes（26%） | 通过 |

ESP-IDF 编译验证（IDF 5.3 Docker）：

| 生成器 | 大小 | 结果 |
|--------|-----:|------|
| SSD1306 | `0x35640`（79% free） | 通过 |
| ST7789 | `0x39860`（78% free） | 通过 |
| BME280 | `0x35a50`（79% free） | 通过 |
| MPU6050 | `0x332f0`（80% free） | 通过 |

实现要点：

- SSD1306/ST7789 使用 IDF 内置 `esp_lcd`，无需外部组件。
- BME280 使用 `espressif/bme280: ^0.1.1`（依赖 `espressif/i2c_bus`）。
- MPU6050 使用原生 I2C 寄存器读写，避免组件 CMake 依赖问题。
- 生成的 `main/CMakeLists.txt` 带 `REQUIRES driver esp_lcd`。
- BME280 不包含 `driver/i2c.h`，避免与 `i2c_bus.h` 的 `i2c_config_t` 冲突。

测试：

- `tests/test_codegen_p2.py`
  - SSD1306 Arduino/IDF
  - ST7789 Arduino/IDF
  - BME280 Arduino/IDF
  - MPU6050 Arduino/IDF
  - 未知设备拒绝

### 15.4 BLE GATT（P2.5）

实现：

- `codegen/generators/ble_gatt.py`
- `kind`：`ble_gatt`，别名 `ble` / `ble_server`
- `CodeFragment.idf_requires`：按设备追加 CMake `REQUIRES`，BLE 使用 `bt nvs_flash`
- Arduino 使用 `BLEDevice` / `BLEServer` / `BLECharacteristic` / `BLE2902`
- ESP-IDF 使用 NimBLE `ble_gatts_*` + `nimble_port_freertos_init`

参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `device_name` | `ESP32-S3-BLE` | 广播名称，≤ 20 字符 |
| `service_uuid16` | `0xFFE0` | 16-bit Service UUID |
| `char_uuid16` | `0xFFE1` | 16-bit Characteristic UUID |
| `initial_value` | `Hello from ESP32-S3` | 初始值，≤ 63 字符 |

生成行为：

- Service/Characteristic 支持 Read/Write/Notify 标志。
- 手机写入后串口打印 `phone wrote: ...`。
- 断开后自动重新广播。
- IDF `sdkconfig.defaults` 自动启用 NimBLE Peripheral/Broadcaster。

验证：

| 项目 | 结果 |
|------|------|
| Arduino CLI（esp32:esp32:esp32s3） | 567,668 bytes（43%），通过 |
| ESP-IDF 5.3 Docker | `ble_gatt_demo.bin` `0x7c0d0`（52% free），通过 |
| ESP32-S3 真机 | 烧录成功，串口 `advertising as "ESP32-S3-BLE"` |

测试：

- `tests/test_codegen_ble.py`
  - Arduino/IDF 生成内容
  - 自定义设备名/UUID/初始值
  - `ble` 别名
  - 非 16-bit UUID / 过长名称拒绝

> 手机连接、读写和通知仍属于人工验证项；当前只确认广告广播。

### 15.5 当前限制

1. **P2 未做硬件验证**：只验证编译，没有连接 SSD1306/ST7789/BME280/MPU6050。
2. **多 I2C 设备可能冲突**：BME280 使用 `i2c_bus`，MPU6050 使用 legacy `i2c_driver_install`；同一工程同时使用多个 I2C 设备时可能重复初始化。
3. **显示内容不完全一致**：Arduino 会绘制文字/填充颜色；IDF 只初始化并打开面板，尚未生成文本/位图绘制代码。
4. **Arduino 生成物是 `platformio.ini + src/main.cpp`**：Arduino CLI 编译时需要转换成 `.ino` sketch 或使用 PlatformIO。
5. **BLE 手机连接未验证**：只确认广播，手机连接/读写/通知需人工确认。
6. **P3/P4 未开始**：CAN/DAC/Touch/深睡/LVGL/摄像头/音频尚未接入。

### 15.6 本轮改动文件

```
src/esp32_agent/models.py                    # DeviceSpec + ProjectSpec.devices
src/esp32_agent/codegen/__init__.py          # result / capability / scaffold
src/esp32_agent/codegen/capabilities.py      # P0
src/esp32_agent/codegen/kinds.py             # P0
src/esp32_agent/codegen/fragment.py          # P1
src/esp32_agent/codegen/common.py            # 跳过 device protocols
src/esp32_agent/codegen/arduino.py           # fragment 合并
src/esp32_agent/codegen/espidf.py            # fragment 合并 + idf_component.yml
src/esp32_agent/codegen/generators/*         # P1/P2
src/esp32_agent/cli.py                       # --allow-unsupported
tests/test_codegen_capabilities.py           # P0/P1
tests/test_codegen_p2.py                     # P2
tests/test_codegen_ble.py                    # BLE GATT
tests/test_cli.py                            # 未知协议/脚手架
```

本次新增测试：**125 passed**。

### 15.7 下一步

1. 多设备片段去重与 I2C 总线复用（BME280 i2c_bus 与 MPU6050 legacy I2C 的统一）。
2. 为 IDF 显示生成文本/位图绘制代码，与 Arduino 内容保持一致。
3. 为 P2 增加硬件测试（有设备时）。
4. P3：CAN/DAC/Touch/深睡/SD。
5. P4：LVGL/摄像头/音频骨架。
