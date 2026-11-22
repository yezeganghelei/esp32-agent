# 器件扩展与校验方案（Device extension & validation）

> 版本：v1.0 ｜ 日期：2026-11-22 ｜ 适用范围：ens32-agent 内新增 LCD / Sensor / Touch / Camera 等器件

## 1. 目标

新增一个器件时，不仅要能"生成代码"，还要能：
- 知道它在该板上的**真实引脚/总线/供电**；
- 判断用户的引脚/参数**是否与板卡一致**；
- 失败时能**自动指向对应技能**；
- 有**测试**保证不退化。

## 2. 分层模型

```
chip facts ── board profile ── validate ── codegen/recipe ── hints ── skills ── coverage
 (芯片)        (板卡/模组)      (校验)       (生成/配方)     (日志)   (知识)    (守卫)
```

- **chip facts**：`facts/chips/*.json`，芯片级（GPIO/ADC/strapping/flash/PSRAM USB）。
- **board profile**：`facts/boards/<id>/board.json`，板卡级（onboard 器件、reserved、headers、flash/PSRAM）。
- **validate**：引脚级 + 总线级 + 器件级 + 时序级（见 §5）。
- **codegen/recipe**：ESP-IDF 生成器或"厂商组件配方"；复杂驱动不自己造。
- **hints**：日志/错误 → 技能；未知故障用 `troubleshoot` 的技能检索兜底。
- **skills**：排障/设计知识；`check_skill_coverage.py` 保证不漏注册。
- **coverage**：`pytest` + `scripts/check_skill_coverage.py` 防回归。

## 3. 器件插件契约

每个器件类型（kind）提供：

| 项 | 内容 |
|---|---|
| `kind` | 唯一标识（`camera`、`lcd`、`sensor`、`touch` …） |
| `board hooks` | `board.json` 中 `onboard.devices[]`/`onboard.<kind>` 的引脚与参数 |
| `pin resolver` | 优先 `device.pins`，否则从 board profile 取默认 |
| `validator` | 引脚红线、总线、供电、时序、与其它器件冲突 |
| `generator/recipe` | ESP-IDF 生成器或厂商组件初始化配方 |
| `hints` | 常见失败日志 → 技能 |
| `skill` | 对应排障技能 |
| `tests` | 生成 + 校验测试 |

## 4. board.json 扩展

推荐逐步从固定键（`rgb_led`/`camera`/`sdcard`）过渡到统一列表：

```json
"onboard": {
  "devices": [
    { "kind": "camera", "interface": "DVP", "bus": "dvp",
      "pins": { "xclk": 15, "siod": 4, "sioc": 5, "vsync": 6, "href": 7, "pclk": 13,
                "d0": 11, "d1": 9, "d2": 8, "d3": 10, "d4": 12, "d5": 18, "d6": 17, "d7": 16 },
      "params": { "psram": true } }
  ]
}
```

兼容旧字段：校验/生成时若没有 `onboard.devices`，回退到 `onboard.camera` / `onboard.sdcard` 等。

## 5. 校验分级

| 级别 | 内容 | 示例 code |
|---|---|---|
| 引脚级 | 非法 GPIO、Flash/input-only/strapping、重复、板卡 reserved | `INVALID_GPIO` / `FLASH_PIN` / `BOARD_RESERVED` |
| 总线级 | I2C 上拉、地址冲突、SPI CS、UART 复用 | `MISSING_PULLUP` |
| 器件级 | 器件引脚与板卡 onboard 是否一致、器件间冲突 | `CAMERA_BOARD_MISMATCH` / `CAMERA_SD_CONFLICT` |
| 资源/时序 | PSRAM 需求、XCLK 频率、LCD 时序、Touch 校准 | `CAMERA_NEEDS_PSRAM` |

原则：
- 能确定的硬件冲突 → **error**；只是提示/可外接 → **warning**。
- 不臆造：无法从原理图/板卡档案确认的，按 `未验证` 处理并给出人工确认项。

## 6. 代码生成规则

> 详细规则见 [`esp32-agent-codegen-rules.md`](esp32-agent-codegen-rules.md)。

- ESP-IDF：生成可编译的初始化骨架；复杂驱动用托管组件（`esp32-camera`、`esp_lcd`、`esp_lvgl_port`、`touch_element`）。
- Arduino：只在该器件路径已验证时支持；未验证的器件明确报错/标注"未验证"，不静默生成坏代码。
- 生成器必须：
  - 从 `device.pins` 或 board profile 解析引脚；
  - 缺引脚时给出明确错误；
  - 在 `frag.references` 写入对应技能，便于追溯。

## 7. hints / skills

- 已知失败模式 → 加 hint（日志匹配 → 技能 + actions）。
- 未知失败 → `troubleshoot` 自动检索技能库（`search_skills` 兜底）。
- 新增技能后必须 `python scripts/build_skill_registry.py`；`pytest` 的覆盖率测试会拦截漏注册。

## 8. 知识来源与置信度

技能/报告中标注：
- `[board]` 来自本板原理图/board.json（可核对）
- `[skill]` 来自技能库
- `[general]` 通用工程知识（未在本次核对）
- `[verify]` 需 datasheet/实测确认

## 9. Camera（第一个实现）

- **board hook**：`onboard.camera`（DVP 引脚，来自原理图/pinout OCR）。
- **spec**：
  ```json
  { "target": "esp32s3", "board": "esp32s3-camera-coreboard-v1.0",
    "devices": [{ "kind": "camera", "params": { "frame_size": "QVGA", "pixel_format": "JPEG" } }] }
  ```
- **validator**：板卡一致性、SD 冲突、PSRAM 需求、引脚红线。
- **generator**：ESP-IDF，生成 `esp_camera_init` + 抓帧测试，托管组件 `espressif/esp32-camera`。
- **hints/skill**：`CAMERA_PROBE_FAILED` → `esp32-camera-sccb-probe-failure`；另有 `esp32-camera-pipeline`。
- **example**：`examples/esp-idf/camera-bringup`（含 SCCB 探测）。

### 9.1 LCD（本次）

- **kinds**：`st7789`/`ili9341`（SPI LCD）、`ssd1306`/`sh1106`（I2C OLED）。
- **board hook**：`onboard.lcd`（mosi/sclk/cs/dc/rst/bl）或 `onboard.oled`（sda/scl）；也可用 `device.pins`。
- **validator**：缺引脚、Flash/strapping/input-only、重复、板卡 reserved、SPI pclk 上限、板卡一致性。
- **codegen**：ESP-IDF `esp_lcd` 骨架（已存在）+ Arduino 完整路径。
- **hint**：`LCD_INIT_FAILED` → `esp32-lvgl-and-displays`。
- **未做真机验证**（当前无 LCD 硬件）。

### 9.2 Sensor（本次）

- **kinds**：`bme280`/`bmp280`、`mpu6050`（I2C）。
- **board hook**：`onboard.i2c`（sda/scl）；也可用 `device.pins`。
- **validator**：缺引脚、I2C 地址范围/冲突、SDA/SCL 总线不一致、Flash/strapping/input-only、板卡 reserved。
- **codegen**：BME280（托管组件 `espressif/bme280`）、MPU6050（`driver/i2c`）已有。
- **hint**：`SENSOR_NOT_FOUND` → `esp32-i2c-bus`。

### 9.3 Touch（本次）

- **kind**：`touch`（别名 `touchpad`）。
- **spec**：`params.channels`（触摸通道号）；可选 `device.pins.ch<N>` 记录对应 GPIO。
- **validator**：target 是否支持 touch、通道范围（ESP32 0-9，S2/S3 1-14）、重复、通道↔GPIO 映射、Flash/strapping、板卡 reserved。
- **codegen**：ESP-IDF（S3 touch v2：`touch_pad_config` / `touch_pad_fsm_start` / `touch_pad_read_raw_data`）。
- **hint**：`TOUCH_NOT_WORKING` → `esp32-touch-and-input`。
- **注意**：Touch 代码生成目前限 ESP32-S3（v2 API）；其他 target 仅做校验。

## 10. 路线图

1. **Camera**（本次）：generator + validator + tests + hint/skill。
2. **LCD（已完成框架层）**：`onboard.lcd/oled` 回落、引脚/时钟校验、`LCD_INIT_FAILED` hint；`esp_lcd` 生成器已有。
3. **Sensor（已完成框架层）**：I2C 地址/总线校验，复用现有 BME280/MPU6050 生成器，`SENSOR_NOT_FOUND` hint。
4. **Touch（已完成框架层）**：通道/GPIO 校验、ESP-IDF S3 生成器、`TOUCH_NOT_WORKING` hint。

## 11. 新增器件检查清单

- [ ] board.json 记录 onboard 引脚/总线/供电
- [ ] 注册 `kind` 与 generator
- [ ] 引脚/总线/器件级校验 + 错误码
- [ ] 至少一个 hint + 技能
- [ ] 生成器/配方可编译（或明确标注未验证）
- [ ] tests：生成内容 + 校验结果
- [ ] 重建 registry；跑 `check_skill_coverage.py` 与 `pytest`
- [ ] 通过 [`device-acceptance-gate.md`](device-acceptance-gate.md)（G1–G5）
