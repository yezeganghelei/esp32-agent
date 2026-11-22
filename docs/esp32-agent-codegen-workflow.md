# ESP32-Agent 当前代码生成流程

> 版本：v0.1  
> 日期：2026-11-21  
> 范围：记录 `esp32-agent` 目前“从需求到代码、编译、烧录、测试”的实际流程，以及 `codegen` 与人工/LLM 的分工。  
> 说明：本文描述的是**当前实现**，不是目标架构；扩展计划见 `esp32-agent-codegen-extension.md`。

---

## 一、总览

一句话：**读约束 → 查事实 → 选 API → 写工程 → 静态校验 → 编译 → 烧录 → 串口验证 → 迭代 → 记录证据**。

```
用户需求
   │  ESP32-S3 / GPIO48 / 橙色 / IDF 或 Arduino
   ▼
事实与约束
   │  chip facts、板卡 Flash/PSRAM、GPIO 可用性、框架 API
   ▼
路径选择
   ├─ codegen 支持 → 确定性生成
   └─ 不支持 → LLM 按参考文档手写
   ▼
工程脚手架
   │  CMakeLists / main.c / idf_component.yml / .ino / project.json
   ▼
静态校验
   │  esp32-agent validate → VALID
   ▼
编译
   │  Docker ESP-IDF / arduino-cli compile
   ▼
烧录
   │  esp32-agent flash / arduino-cli upload
   ▼
测试
   │  device info、串口日志、LED 目视
   ▼
记录
   README + 构建结果 + FQBN + 日志
```

---

## 二、两条生成路径

### 2.1 路径 A：codegen 确定性生成

适用：

- GPIO 输出/输入
- I2C
- SPI
- UART
- PWM
- ADC
- 1-Wire
- WS2812 / SSD1306 / ST7789 / BME280 / MPU6050（P0–P2 已接入）

流程：

```python
from esp32_agent.models import ProjectSpec
from esp32_agent.facts import load_chip
from esp32_agent.codegen import generate_project

spec = ProjectSpec.from_dict(json.load(...))
chip = load_chip(spec.target)
files = generate_project(spec, chip)   # {相对路径: 内容}
```

特点：

- 规则 + 字符串模板
- 输出稳定、可测试
- 不调用 LLM
- 仅覆盖上述协议

### 2.2 路径 B：LLM 手写（codegen 不支持时）

适用：

- WS2812 / NeoPixel
- SSD1306 / ST7789 / LVGL
- 传感器驱动
- CAN / DAC / Touch / 深睡
- 摄像头 / 音频 / SD

流程：

1. 查芯片与引脚事实。
2. 查框架 API/组件版本。
3. 手写工程文件。
4. 用 `validate`、编译、烧录、串口测试验证。

> 当前 WS2812 示例走的是路径 B，不是 `codegen` 生成。

---

## 三、详细步骤

### 3.1 解析需求

提取：

- 目标芯片/板卡（ESP32-S3 DevKitC-1）
- 引脚（GPIO48）
- 外设/颜色/参数（WS2812、橙色 `RGB(255,165,0)`）
- 框架（ESP-IDF / Arduino）
- 约束（16MB Flash、8MB Octal PSRAM、原生 USB）

### 3.2 收集事实

```powershell
esp32-agent chip esp32s3
esp32-agent validate examples\...\project.json
```

同时记录：

- `esptool flash_id`：芯片、MAC、Flash、PSRAM
- 板卡 USB：`VID_303A&PID_1001`（原生 USB-Serial/JTAG）
- 当前串口：`COM4`

### 3.3 选择 API

**ESP-IDF**

- 组件：`espressif/led_strip: ^2.5.0`
- API：`led_strip_new_rmt_device()` → `led_strip_set_pixel()` → `led_strip_refresh()`
- 依赖写入 `main/idf_component.yml`

**Arduino**

- 使用 core 自带 `neopixelWrite()`（`esp32-hal-rgb-led.h`）
- 不引入外部库
- 通过 `arduino-cli board details` 确认 FQBN 选项

### 3.4 生成工程文件

ESP-IDF：

```
CMakeLists.txt
main/CMakeLists.txt
main/main.c
main/idf_component.yml
sdkconfig.defaults
project.json
README.md
```

Arduino：

```
ws2812-orange.ino
project.json
README.md
```

### 3.5 静态校验

```powershell
esp32-agent validate examples\esp-idf\ws2812-orange\project.json
esp32-agent validate examples\arduino\ws2812-orange\project.json
```

结果：`VALID`，0 errors / 0 warnings。

### 3.6 编译

ESP-IDF（Docker）：

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\ws2812-orange:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

Arduino：

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,USBMode=hwcdc,CDCOnBoot=cdc,PartitionScheme=default,UploadSpeed=921600"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload -p COM4 --fqbn $fqbn examples\arduino\ws2812-orange
```

### 3.7 烧录

ESP-IDF：

```powershell
esp32-agent flash examples\esp-idf\ws2812-orange --framework espidf --port COM4 --yes
```

Arduino：

```powershell
arduino-cli compile --upload -p COM4 --fqbn $fqbn examples\arduino\ws2812-orange
```

### 3.8 测试

```powershell
esp32-agent device info --port COM4
esp32-agent monitor --port COM4 --framework espidf --path examples\esp-idf\ws2812-orange
```

期望：

```
GPIO48 WS2812 set to orange RGB(255,165,0)
LED=orange RGB(255,165,0) uptime=0s
LED=orange RGB(255,165,0) uptime=2s
```

同时目视确认 RGB LED 为橙色。

### 3.9 迭代与排障

- 板子停在下载模式 → 松开 BOOT，按 RST/EN。
- 端口被占用 → 关闭其他 monitor/IDE，或用 `device info` 查 `PORT_BUSY`。
- 串口无输出 → 检查 baud、console 路由、`USBMode/CDCOnBoot`。
- Arduino 首启 coredump 旧数据 → 非致命，可忽略或擦除。
- 编译缺组件 → 检查 `idf_component.yml` / `lib_deps`。

### 3.10 记录证据

- 构建产物大小
- FQBN / IDF 版本
- 串口日志
- README：构建、烧录、测试命令与颜色常量

---

## 四、以 WS2812 为例的实际结果

| 项目 | ESP-IDF | Arduino |
|------|---------|---------|
| 工程 | `examples/esp-idf/ws2812-orange` | `examples/arduino/ws2812-orange` |
| 颜色 | `RGB(255,165,0)` | `RGB(255,165,0)` |
| 框架 | ESP-IDF 5.3.6（Docker） | esp32:esp32 3.3.10 |
| 组件/库 | `espressif/led_strip` | 自带 `neopixelWrite` |
| 编译 | 成功 | 成功，314,722 bytes |
| 烧录 | 成功 | 成功 |
| 测试 | 串口 + LED | 串口 + LED |
| 板卡 | 16MB Flash / 8MB PSRAM | 同左 |
| 串口 | COM4 | COM4 |

---

## 五、确定性与 LLM 分工

| 环节 | 谁做 | 说明 |
|------|------|------|
| 引脚校验 | 确定性工具 | `esp32-agent validate` |
| 编译 | 确定性工具 | IDF/Docker、Arduino CLI |
| 烧录 | 确定性工具 | esptool / arduino-cli |
| 端口与 boot mode | 确定性工具 | `device info` / `doctor --serial` |
| 查 API、选库、写代码 | LLM | 读头文件/文档后生成 |
| 读日志、定位问题 | LLM + hints | 错误分类与建议 |
| 目视 LED | 人 | 主机无法确认 |

---

## 六、当前 codegen 内部

```
src/esp32_agent/codegen/
├── __init__.py       # generate_project_result / generate_project
├── capabilities.py   # 未知协议/设备防护
├── kinds.py          # RAW_BUSES / DEVICE_KINDS / aliases
├── fragment.py       # CodeFragment / GenerationContext / GeneratedProject
├── common.py         # categorize / roles / symbols / defines / board
├── arduino.py        # platformio.ini + src/main.cpp
├── espidf.py         # CMakeLists + main/main.c + sdkconfig.defaults
└── generators/
    ├── base.py       # DeviceGenerator
    ├── ws2812.py
    ├── ssd1306.py
    ├── st7789.py
    ├── bme280.py
    └── mpu6050.py
```

支持的原始 `protocol_bus`：

- `gpio`
- `i2c`
- `spi`
- `uart`
- `pwm`
- `adc`
- `onewire`

支持的设备（P0–P2）：

| kind | Arduino | ESP-IDF |
|------|:-------:|:-------:|
| `ws2812` / `neopixel` | 完整 `neopixelWrite` | 完整 `espressif/led_strip` |
| `ssd1306` / `sh1106` | 完整 Adafruit_SSD1306 | 完整 `esp_lcd_panel_ssd1306` |
| `st7789` / `ili9341` | 完整 Adafruit_ST7789 | 完整 `esp_lcd_panel_st7789` |
| `bme280` / `bmp280` | 完整 Adafruit_BME280 | 完整 `espressif/bme280` + `i2c_bus` |
| `mpu6050` | 完整 Adafruit_MPU6050 | 完整原生 I2C 读写 |

未知协议/设备的行为：

- 默认：`UnsupportedCapabilityError`，退出码非 0，不生成错误代码。
- `--allow-unsupported`：生成引脚/TODO 脚手架，并输出 warning。
- **不再**把未知协议静默归到 `gpio_output`。

尚未覆盖：

- CAN / DAC / Touch / 深睡
- LVGL / 摄像头 / 音频
- SD / LittleFS（部分）

> 扩展计划见 `esp32-agent-codegen-extension.md`。

---

## 七、验证与证据

每次生成后至少执行：

1. `esp32-agent validate`（引脚/电气）
2. 编译（Docker IDF 或 Arduino CLI）
3. 烧录
4. `device info`（状态/VID/PID/boot mode）
5. 串口日志
6. 必要时目视硬件

证据保留：

- 编译日志/大小
- FQBN / IDF 版本
- 串口输出
- README

---

## 八、与架构的对应

| 架构阶段 | 当前实现 |
|----------|----------|
| P0 facts | 9 芯片 + board |
| P1 codegen | 7 类协议，模板生成 |
| P1 validate | 引脚/电气校验 |
| P1 build | 本机 + Docker |
| P2 flash | esptool / arduino-cli |
| P2 test | 串口 + 人工目视 |
| HIL | 未实现 |

---

## 九、改进点

1. 给 `codegen` 增加 capability check，未知协议拒绝或回退。
2. 把 WS2812/SSD1306/ST7789 做成生成器模板。
3. 把“期望串口输出”写成自动断言，形成真正的自动化测试。
4. 统一端口占用管理，避免 probe/monitor 并发。
5. 补 MCP / CI / HIL，形成闭环。

---

## 十、结论

> 当前流程是“**codegen 能覆盖就确定性生成，不能覆盖就 LLM 手写 + 工具验证**”。  
> 无论走哪条路径，编译、烧录、串口测试都由确定性工具完成；LLM 负责理解需求、选 API、写代码和解释日志。
