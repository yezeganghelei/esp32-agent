# ESP32-Agent 会话记录（2026-11-22）

> 结构化会话记录，不是逐字 transcript。所有 WiFi 凭据、密码、密钥均已省略/脱敏；实际凭据只保存在本地被 `.gitignore` 忽略的 `secrets.h` 中。

## 1. 会话目标

围绕 `esp32-agent` 仓库完成：

- 专用器件生成器与失败路径加固；
- 16 个 batch 工程的编译/烧录/测试；
- examples 布局统一；
- Arduino / ESP-IDF / MicroPython / ESPHome 多框架支持；
- MicroPython P1/P2/P3、ESPHome P1、ESPHome skills；
- YD-ESP32-S3 板级 pinout 提取；
- 实际硬件工程：OLED Hello、Open-Meteo 天气、股票指数显示；
- 讨论 codegen 与 AI 写业务代码的边界。

## 2. 提交记录（本次会话）

```text
ed489a8 Add OLED stock index display example
4410294 Update OLED weather example to Berlin
f1ad972 Add OLED hello and Open-Meteo weather examples
198798a Add ESPHome skills to the skill registry
fdef50a Add ESPHome P1 YAML generation
3c5fea2 Update YD board pin functions
936fd22 Extract YD-ESP32-S3 pinout from image into board profile
c83da45 Add touch support across frameworks and align generated examples
5436341 Add MicroPython P2 drivers and P3 WiFi/BLE examples
1ac4594 Add MicroPython framework and P1 generation
bc5d06a Add Arduino counterparts for ESP-IDF examples
2470b5b Reorganize examples by framework and track generation specs
231ff1c Add dedicated display/sensor generators and harden I2C failure paths
```

会话开始时 HEAD 为 `403daf3`，结束时为 `ed489a8`。

## 3. 架构与决策

### ADR

- `ADR-0001`：手机接入默认 SoftAP。
- `ADR-0002`：简单器件用模板生成器，复杂场景用 recipe/curated。
- `ADR-0003`：OCR/原理图板卡数据按未验证建议处理。
- `ADR-0004`：批量工程采用编译 + 烧录/串口冒烟作为最低验证。
- `ADR-0005`：Arduino 对应工程与待人工确认清单。
- `ADR-0006`：MicroPython 作为第三框架（P1–P3）。
- `ADR-0007`：ESPHome 作为第四框架（P1）。

### examples 布局

```text
examples/
  specs/                 # 19 个 spec = 16 batch + 3 seed
  esp-idf/<name>/        # curated
  arduino/<name>/        # curated
  micropython/<name>/    # curated (P3)
  esphome/               # P1 预留/生成说明
  generated/<framework>/ # 本地产物，gitignored
```

当前 curated 数量：`esp-idf 9`、`arduino 11`、`micropython 2`。

### 生成器边界

- 生成器 = 本地模板 + spec + chip/board facts，确定性生成：
  - 总线/GPIO 初始化；
  - 器件初始化骨架；
  - 构建文件、依赖、README、references；
  - 能力检查与优雅失败。
- 生成器**不联网抓代码框架**；依赖在编译时由 IDF/PlatformIO/Arduino 安装。
- AI 助手可直接写业务代码（WiFi、HTTP/API、JSON、UI、状态机），但必须编译、烧录、真机验证。
- 复杂应用按 ADR-0002 走 recipe/curated，不强行模板化。

## 4. 生成器与器件支持

### 专用生成器

- `ili9341`：`espressif/esp_lcd_ili9341`。
- `sh1106`：SSD1306 驱动 + 2 列 gap。
- `bmp280`：`esp-idf-lib/bmp280` + `i2cdev`。
- 移除别名：`ili9341→st7789`、`sh1106→ssd1306`、`bmp280→bme280`。
- ADC 工程增加 `esp_adc` REQUIRES。
- OLED legacy `esp_lcd_new_panel_io_i2c` 不设置 `.scl_speed_hz`。
- BME280/BMP280/MPU6050 缺器件时打印失败并返回，不 `ESP_ERROR_CHECK` abort。

### MicroPython

- P1：GPIO/I2C/SPI/UART/PWM/ADC/1-Wire/WS2812。
- P2：SSD1306/SH1106/ST7789/ILI9341/BME280/BMP280/MPU6050/Touch；驱动放 `lib/`。
- P3：curated `wifi-softap`、`ble-gatt`。
- 相机不提供 MicroPython 版本。
- 关键问题：`machine.SPI(2)` 在测试固件触发 WDT；显示改用 `machine.SPI(1)`。

### ESPHome

- P1：GPIO/I2C/SPI/UART/PWM/ADC/1-Wire/WS2812 → `<name>.yaml` + README。
- 8/8 `esphome config` 有效，8/8 `esphome compile` 通过（ESPHome 2026.11.1 / ESP-IDF 5.5.6）。
- P2/P3 尚未接入；相机/Webcam 留待后续。
- 新增 4 个 ESPHome skills：
  - `esp32-esphome-yaml-validation`
  - `esp32-esphome-build-flash`
  - `esp32-esphome-camera-web-server`
  - `esp32-esphome-pin-conflicts`
- skill registry：736 条；coverage 0 missing。

## 5. 批量与硬件验证

### 首轮 batch（16 工程）

- 静态校验：16/16 VALID。
- 编译/烧录：16/16。
- 启动正常：11 个。
- 缺器件/显示：5 个（BME280/BMP280/MPU6050/SSD1306/SH1106），修复后优雅失败。
- 摄像头：ESP-IDF 原版与 Arduino 均 `ESP_ERR_NOT_SUPPORTED`，判定硬件/FPC/供电问题。

### Arduino 对应工程

- 6/8 功能通过（串口/主机/目视）；BLE 扫描/连接/读写通过。
- `wifi-softap` AP/HTTP server 启动；客户端 HTTP 未自动化。
- `camera-bringup` / `webcamera` 摄像头硬件未响应。

### MicroPython

- P1 8/8 部署并串口运行通过。
- P2 无实物：OLED/传感器优雅失败；SPI 显示 init OK（功能未验证）。
- P3：BLE 扫描/连接/读写通过；WiFi AP + HTTP 200 通过。

### OLED 实际工程

- **OLED Hello**：
  - Arduino：`hello test` 编译。
  - ESP-IDF：自定义 `esp_lcd` + 5×7 字模；`hello test` 串口 + 目视通过。
- **OLED 天气**：
  - Open-Meteo，显示 1 s / 网络 10 min。
  - 深圳宝安验证后改为**柏林**（52.520, 13.405，Europe/Berlin）。
  - 柏林实测 `0.7 C`、`62%`；屏幕目视通过。
- **OLED 股票**：
  - Eastmoney 全球指数：S&P 500、Dow、Nasdaq 100、DAX、上证、深证。
  - 显示 1 s / 网络 5 s / 翻页 5 s。
  - 实测值（2026-11-22）：SPX 7297.5、DJIA 50774.9、NDX 24129.5、DAX 25441.2、SSE 3606.5、SZSE 10814.0。
  - 屏幕两页目视通过。

## 6. 板级与硬件事实

- 主测试板：ESP32-S3 N16R8（YD / camera 板系列），16 MB flash / 8 MB OPI PSRAM。
- 串口：CH343，端口从 COM5 变到 COM7。
- OLED：0.96" 128×64 I2C，地址 0x3C，SDA=GPIO1，SCL=GPIO2。
- 摄像头：OV2640 引脚 SCCB 无响应；IDF/Arduino 原版均失败，需检查 FPC/供电。
- YD-ESP32-S3-COREBOARD V1.4 已加入 `ESP32-S3-Pinout.jpg` 并更新：
  - J1/J2 22 pin；
  - 修正 J1.2=3V3，J1.21=5V0，J1.22=GND；J2.1/21/22=GND；
  - 新增 `pin_functions`（ADC/TOUCH/FSPI/JTAG/RTC/USB/strapping）；
  - GPIO3/45/46 标记 strapping。

## 7. 关键问题与修复

- ADC 缺 `esp_adc` → 加 REQUIRES。
- SSD1306/SH1106 设置 `.scl_speed_hz` 导致 abort → 移除。
- 传感器缺失时 `ESP_ERROR_CHECK` abort → 优雅失败。
- BMP280 `bmp280_init` 两参数/传感器缺失 → 检查返回值。
- MPU6050 I2C NACK → 检查写寄存器返回值。
- BME280 `i2c_bus` V2 的 “port not initialized” 日志是探测噪声。
- MicroPython `SPI(2)` WDT → `SPI(1)`。
- ESPHome `config`≠硬件；`compile`≠烧录/运行。
- Open-Meteo / Eastmoney 均用 `setInsecure()` 演示；生产需 CA。
- 1 s 网络轮询无意义/易限流：显示 1 s，网络按数据源周期。

## 8. 当前状态与待办

- 当前 HEAD：`ed489a8`；工作区在本记录创建前为 clean。
- 当前板子运行：`oled-stocks`。
- 未完成/未验证：
  - 摄像头硬件（FPC/供电）需复测；
  - P2 真实 OLED/LCD/传感器功能未验证；
  - ESPHome P2/P3 未接入；
  - MicroPython 相机不支持；
  - WiFi 客户端 HTTP 未自动化；
  - ESPHome/stock 类示例生产 TLS 证书未做；
  - codegen CLI `build/flash/monitor` 对 MicroPython/ESPHome 仍是后续阶段。

## 9. 约定

- 只修改/提交 `esp32-agent` 仓库；不碰 sibling repos（除非明确要求）。
- 凭据只放本地 `secrets.h`/`secrets.yaml`，不入库、不写入日志。
- 完成状态区分：`编译通过` ≠ `烧录成功` ≠ `运行通过` ≠ `已验证`。
- 复杂场景优先 recipe/curated；生成器保持确定性、可审查。
