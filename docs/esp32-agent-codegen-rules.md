# ESP32-Agent 代码生成规则

> 版本：v1.0 ｜ 日期：2026-11-22
> 适用范围：`esp32-agent` 的 `codegen` 子系统
> 相关文档：`docs/device-extension-and-validation.md`（器件扩展与校验）

## 一、目标与核心原则

代码生成的目标是：**给定 ProjectSpec，确定性地产出一个可编译工程，并且能追溯到板卡/芯片事实与对应技能。**

核心原则：

1. **确定性**：生成过程是纯 Python 逻辑，运行时**不调用大模型**。
2. **无外部模板文件**：没有 Jinja/独立模板目录；"模板"是生成器类里的 **f-string/字符串字面量**。
3. **数据驱动**：引脚/ADC/strapping/PSRAM/Flash/板载器件来自事实 JSON，不硬编码在模板里。
4. **厂商组件优先**：复杂驱动（摄像头、显示、传感器）通过托管组件引入，不在模板里重写驱动。
5. **可追溯**：每个生成工程带 `README.md`（板卡型号 + references），生成器把技能/芯片 spec 写进 `references`。
6. **可测试**：每个器件生成器都有 pytest；新增器件还要保证能编译。

## 二、生成流水线

```
ProjectSpec (JSON)
  │  models.ProjectSpec.from_dict
  ▼
能力检查  codegen/capabilities.py::find_unsupported
  │        （--allow-unsupported 时改为 TODO 脚手架）
  ▼
校验      validate/pinmap.py::validate_pinmap
  │        （引脚/总线/器件/板卡；错误则拒绝生成）
  ▼
器件收集  generators/__init__.py::collect_devices
  │        （显式 devices + 由 pins 推导的 ws2812）
  ▼
器件片段  每个 DeviceGenerator.<framework>() → CodeFragment
  │
  ▼
合并      fragment.CodeFragment.merge
  │
  ▼
框架发射  codegen/espidf.py::generate 或 codegen/arduino.py::generate
  │
  ▼
生成工程  GeneratedProject{files, warnings, references, dependencies}
  │        codegen/__init__.py::_metadata + _render_readme
  ▼
写盘      cli.py::_cmd_generate（拒绝校验错误，打印警告）
```

## 三、CodeFragment 契约

`src/esp32_agent/codegen/fragment.py::CodeFragment`：

| 字段 | 用途 |
|---|---|
| `includes` | `#include ...` 列表 |
| `defines` | `#define ...` / 常量 |
| `globals` | 全局变量/对象 |
| `setup` | 初始化调用（放入 `app_main` / `setup()`）|
| `loop` | 周期逻辑（Arduino `loop()`；ESP-IDF 放入 `app_main` 末尾）|
| `init_functions` | 完整的静态初始化函数体 |
| `platformio_libs` | Arduino 库依赖 |
| `idf_components` | ESP-IDF 托管组件（写进 `main/idf_component.yml`）|
| `idf_requires` | ESP-IDF 组件 `REQUIRES` |
| `sdkconfig` | 生成器附带的 Kconfig 行 |
| `warnings` | 生成时提示 |
| `references` | 技能/芯片 spec 路径（写入 README 元数据）|

`CodeFragment.merge()` 去重并合并多个器件片段。

## 四、器件生成器规则

位置：`src/esp32_agent/codegen/generators/<kind>.py`
基类：`generators/base.py::DeviceGenerator`

必须满足：

1. **声明 kind**：`kind = "..."`，可选 `aliases`；并加入 `codegen/kinds.py` 的 `DEVICE_KINDS`/`ALIASES`。
2. **注册**：在 `generators/__init__.py` 的 `GENERATORS` 列表中加入实例。
3. **引脚解析**：
   - 优先 `device.pins`；
   - 其次 `board.onboard.<section>`（如 `lcd`/`oled`/`camera`/`i2c`/`touch`）；
   - 缺引脚必须有明确 `ValueError`，不得静默生成坏代码。
   - 共用工具：`generators/_util.py::resolve_pin`。
4. **参数读取**：从 `device.params` 读取（尺寸、格式、地址、通道等），非法值给出清晰错误。
5. **框架实现**：
   - 已验证的框架实现 `espidf()` / `arduino()`；
   - 未验证的框架必须**明确报错或标注未验证**，不生成表面可编译但功能错误的代码。
6. **依赖**：使用托管组件时写入 `frag.idf_components`（如 `espressif/esp32-camera`）。
7. **引用**：把对应技能路径写入 `frag.references`。
8. **警告**：引脚来自手填而非板卡、或存在未验证项时写 `frag.warnings`。
9. **测试**：`tests/test_codegen_<device>.py` 至少覆盖生成内容关键字符串；复杂器件要求可编译。

当前模板生成器（`generators/`）：

- 总线级：GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire
- 器件：`ws2812`、`ssd1306`、`st7789`、`ili9341`（`espressif/esp_lcd_ili9341`）、
  `sh1106`（SSD1306 驱动 + 2 列 gap）、`bme280`、`bmp280`（`esp-idf-lib/bmp280`）、
  `mpu6050`、`camera`（ESP-IDF 骨架）、`touch`（ESP32-S3）

I2C 器件失败路径约定（实测 ESP-IDF 5.3 + ESP32-S3）：

- OLED（SSD1306/SH1106）走 legacy `esp_lcd_new_panel_io_i2c` 时**不要设置
  `.scl_speed_hz`**（设置会 abort），总线速率由 `i2c_param_config` 决定。
- 传感器/显示初始化用 `if (err != ESP_OK) { printf(...); return; }`，
  不要用 `ESP_ERROR_CHECK` 包住“器件可能不存在”的 init。
- `espressif/bme280` 的 `i2c_bus` V2 首次创建时会打印
  `i2c.master: this port has not been initialized`（V2 探测噪声），随后正常建 bus；
  真正失败看 chip ID / `BME280 init failed`。

## 五、框架发射器规则

### ESP-IDF（`codegen/espidf.py::generate`）
输出文件：

```
CMakeLists.txt
main/CMakeLists.txt
main/main.c
sdkconfig.defaults
main/idf_component.yml   # 仅当有托管组件
```

- `main.c`：`#include` + defines + globals + init 函数 + `app_main`。
- `main/CMakeLists.txt`：`REQUIRES` 固定 `driver esp_lcd` + 片段需求。
- `sdkconfig.defaults`：
  - `CONFIG_IDF_TARGET`；
  - 板卡派生：`flash_size/mode/freq`、`SPIRAM`/`MODE`/`SPEED`、`sdkconfig_defaults`；
  - 生成器片段 `frag.sdkconfig`；
  - 工程级 `spec.sdkconfig` 覆盖（choice 类按组替换，避免冲突）。

### Arduino（`codegen/arduino.py::generate`）
输出文件：

```
src/main.cpp
platformio.ini
```

- `setup()` 合并 `frag.setup`，`loop()` 合并 `frag.loop`。
- `platformio.ini` 加入 `frag.platformio_libs` 与板卡/框架配置。

### 元数据与 README（`codegen/__init__.py`）
- `_metadata`：遍历 devices → `generator.references()` + `fragment.references`，收集 `idf_components`/`platformio_libs`。
- `_render_readme`：写板卡型号（来自 `board.json`）+ 所有 references。
- 芯片 spec：`skills/specs.py::spec_reference_path`，自动加入 references（如 `esp32-s3/specs.md`）。

## 六、数据来源分层（"模板"到底从哪来）

| 层 | 来源 | 是否参与拼代码 |
|---|---|---|
| 器件模板 | `generators/*.py` 内嵌字符串 | 是 |
| 框架骨架 | `espidf.py` / `arduino.py` 字符串拼接 | 是 |
| 芯片事实 | `facts/chips/*.json` | 是（引脚/ADC/strapping/PSRAM/USB/UART）|
| 板卡事实 | `facts/boards/<id>/board.json` | 是（onboard/reserved/flash/PSRAM）|
| 技能/知识 | `skills/corpus/**`、`skills/data/registry.json` | **否**，仅写入 references |
| 板卡档案生成 | `facts/boardgen.py` + `scripts/generate_board_profile.py` | 否（离线生成 board.json）|
| 驱动实现 | 托管组件（`espressif/esp32-camera`、`espressif/bme280`、`espressif/led_strip` 等）| 否，只写依赖 |

> 结论：没有"外部模板文件"；**模板 = 生成器里的 Python 字符串**，**数据 = facts/board JSON**。

## 七、生成器 vs 配方/示例

- **模板生成器**：边界清晰、可在多块板上复用的器件（GPIO、I2C 传感器、SPI LCD、WS2812、电容触摸、BLE）。
- **配方/示例**（不自研模板）：复杂组合或强时序/大依赖的器件，如
  `examples/esp-idf/camera-bringup`、`examples/esp-idf/webcamera`、`examples/esp-idf/wifi-softap`。
  框架只在 board/校验/hints/skills 层接入。

判断标准：如果"模板化"会变成重写驱动或复制大段初始化序列，就改用**厂商组件 + 示例**。

## 八、校验与生成的关系

- `validate` 在 `generate` 之前执行；**错误 → 拒绝生成**，警告 → 打印后继续。
- 校验分级（详见 `device-extension-and-validation.md`）：
  - 引脚级：`INVALID_GPIO` / `FLASH_PIN` / `STRAPPING_PIN` / `DIRECT_CONFLICT`
  - 板卡级：`BOARD_RESERVED` / `BOARD_RGB_PIN` / `CAMERA_BOARD_MISMATCH` / `DISPLAY_BOARD_MISMATCH`
  - 器件级：`CAMERA_SD_CONFLICT`、`I2C_ADDRESS_CONFLICT`、`I2C_BUS_MISMATCH`、`TOUCH_*`
- 生成器**不重复做引脚校验**，只做"解析不到就报错"。

## 九、追溯与置信度

- 生成工程 README 必须包含：板卡型号 + references（技能/芯片 spec）。
- 文档/技能/报告中标注来源：
  - `[board]` 板卡原理图/board.json
  - `[skill]` 技能库
  - `[general]` 通用工程知识（未核）
  - `[verify]` 需 datasheet/实测确认
- 不得把"编译通过"写成"真机验证"。

## 十、测试与守卫

- 单元：`tests/test_codegen_*.py`（生成内容、参数、错误路径）。
- 校验：`tests/test_validate_*.py`。
- 技能：`tests/test_skills_registry.py`（registry 覆盖 corpus、新技能已注册）。
- 覆盖率守卫：`scripts/check_skill_coverage.py`。
- 复杂器件：用 Docker `espressif/idf:release-v5.3` 实际编译生成工程。
- 器件完成度按 [`device-acceptance-gate.md`](device-acceptance-gate.md) 的 G1–G5 验收；**编译通过不算完成**。

## 十一、新增器件检查清单

- [ ] `kinds.py` 注册 kind/aliases
- [ ] `generators/<kind>.py` 实现 `espidf()`/`arduino()`（或明确仅支持某框架）
- [ ] 引脚解析：`device.pins` → `board.onboard.<section>` → 报错
- [ ] 托管组件写入 `idf_components`/`platformio_libs`
- [ ] `frag.references` 写入技能
- [ ] `validate/pinmap.py` 增加器件级校验（或确认复用）
- [ ] hint（日志 → 技能）
- [ ] 测试（生成 + 校验），必要时编译验证
- [ ] 重建 skill registry（若新增技能）；跑 `check_skill_coverage.py` 与 `pytest`
- [ ] 生成工程 README 带板卡型号与 references
- [ ] 通过验收门 G1–G5（真机证据 + 失败模式 + 文档）

## 十二、已知限制

- 每个器件模板需人工编写/维护；模板质量取决于对驱动/时序的理解。
- Arduino 覆盖不完整：部分器件仅 ESP-IDF（如 camera/touch）。
- 复杂组合（webcam、Wi-Fi+HTTP）走示例/配方，不走模板。
- 板卡引脚来自 OCR/手工核对，需以原理图/实测为准。

## 十三、外部复杂工程：如何提炼生成规则

面对外部复杂工程（如 ESPHome、人脸识别、ESP32 部署）时，给一个示例/仓库后，
可以做的是 **"阅读 → 归纳 → 编码为规则/生成器/配方"**；这不是自动训练模型，
也不保证一次完整复刻大型框架。能否落地取决于 **范围、许可、可编译性、可验证性**。

### 13.1 能力边界

| 能做 | 不能做 |
|---|---|
| 读代码/文档，提取目录结构、初始化顺序、依赖、内存/分区要求 | 自动"学会"并 1:1 复刻 ESPHome 这类超大框架 |
| 把规则写成文档、Spec schema、生成器/配方、校验、hint、技能、测试 | 凭空生成可用的人脸识别模型/标签/调参 |
| 用 Docker 编译验证；有板子时做真机验证 | 在没有硬件/数据时保证功能正确 |
| 把外部工程包成托管组件/适配层，避免复制代码 | 绕过许可证直接抄 GPL 代码 |

### 13.2 三类示例的现实路径

1. **ESPHome**
   - 它是"YAML 配置 → C++ 代码生成"的巨型组件框架（数百组件）。
   - 现实做法二选一：
     - 生成 ESPHome **YAML**（而不是 C++）：我们产出 spec→YAML，交给 ESPHome 编译；
     - 只做**子集**（如 sensor/display/camera 若干组件）的自有生成器。
   - 不要复刻全量；注意 **GPLv3/许可**，不要复制其模板源码。

2. **人脸识别（ESP-WHO / esp-dl）**
   - 做成**配方/示例**：camera + 模型加载 + 推理任务 + 结果输出 + PSRAM/分区要求。
   - 生成骨架并校验（PSRAM、分区、摄像头、任务栈）；**模型文件/标签/阈值仍由用户提供**。
   - 可验证：编译 + 真机摄像头/推理日志；识别准确率需数据和测试。

3. **ESP32 部署**
   - 最适合模板化：`partitions.csv`、`sdkconfig.defaults`、flash/OTA 命令、分区大小校验。
   - 数据来自 `board.json`（flash/PSRAM/分区）+ spec（OTA、storage、app 大小）。

### 13.3 把"示例 → 规则"的标准流程

1. **定范围**：要生成什么（输入 spec、输出工程），不做什么。
2. **抽不变量**：目录结构、配置 schema、init 顺序、引脚/总线、内存/分区、依赖、失败模式。
3. **定义 Spec**：把用户输入变成结构化 JSON（字段 + 校验）。
4. **编码**：`DeviceGenerator` 模板，或复杂场景的"配方/示例"。
5. **配套**：`validate` 规则 + hint + skill + tests。
6. **验证**：Docker 编译；有硬件则串口/行为证据。
7. **记录**：写入本文档同类规则，并加覆盖率守卫。

### 13.4 需要用户提供

- 示例仓库/版本（最好能本地构建）；
- **明确范围**（例如"只生成 ESPHome 的 sensor+display 配置"）；
- 目标板（board.json）；
- 许可信息（能否引用/派生）；
- 可用的编译/真机环境。

### 13.5 建议的 MVP（三选一）

- A) **ESPHome 子集→YAML 生成器**（不碰其 C++ 模板，规避 GPL 风险）；
- B) **ESP-WHO 人脸检测配方**（camera + 模型 + 推理日志，含 PSRAM/分区校验）；
- C) **部署生成器**（partitions/sdkconfig/flash/OTA 规则化）。

### 13.6 风险与限制

- **许可**：ESPHome 等项目的代码/模板许可需先确认，禁止直接复制派生。
- **漂移**：外部工程升级会导致模板失效，需要固定版本与回归测试。
- **范围蔓延**：大框架必须切子集，否则维护成本失控。
- **验证**：编译通过不等于功能正确；识别/部署类需真机与数据验证。
- **模型/数据**：人脸识别等无法由代码生成替代模型、标注与调参。
