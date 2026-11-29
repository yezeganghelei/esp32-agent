# ESP32-Agent 统一智能体架构方案

> 版本：v0.5（方案 + P0/P1/P2-烧录 + Skill 整合 + Codegen P0–P2.5/BLE + 知识库整合 + 执行报告规范）  
> 日期：2026-11-22  
> 实现状态：P0 统一底座、P1 生成/校验/编译、P2 烧录、S1–S4 Skill 整合、Codegen P0–P2.5（含 BLE GATT）、知识库本地索引/auto 回退、执行报告规范已完成；HIL 与真机回归待做。  
> 范围：把 `esp-rag` 知识库与三个 ESP32 技能工程结合，构建"自然语言 → 代码生成 → 引脚校验 → 编译验证 → 烧录 → HIL → 真机回归"的闭环智能体。  
> 说明：用户所述的 `../esp32-rag` 实际目录为 `D:\09.WorkSpace\esp-rag`，本文简称 `esp-rag`。

---

## 一、背景与目标

### 1.1 问题

现有四个工程各自解决了链路的一段，但没有一个能端到端回答：

> 用户用自然语言描述需求，系统能否生成可编译、可烧录、并在真实板子上通过回归的 ESP32 固件？

现状断点：

- 有知识，但不能生成代码；
- 能生成代码，但只到初始化骨架；
- 能校验引脚，但不编译、不烧录；
- 能静态检查，但没有真机证据；
- 有 RAG，但没有执行闭环。

### 1.2 目标

1. **自然语言入口**：描述芯片、板卡、外设与约束。
2. **代码生成**：产出可编译的 Arduino / ESP-IDF 工程骨架。
3. **引脚校验**：生成前后都做硬约束检查，错误直接阻断。
4. **编译验证**：PlatformIO / ESP-IDF 实际编译。
5. **烧录**：设备发现、参数校验、烧录、复位。
6. **HIL**：串口断言、外设自检、复位原因、看门狗/超时。
7. **真机回归**：多板/多次/边界回归，产出可审计证据。
8. **学习闭环**：失败案例回流知识库，下一次可检索。

### 1.3 非目标

- 不做通用 IDE / 语言服务器。
- 不替代 Espressif 官方工具链与数据手册。
- 不做安全认证、功能安全认证。
- 不自动提交/推送代码，不绕过人工授权烧录。
- 不在没有硬件的情况下伪造 HIL 结果。

### 1.4 成功指标（KPI）

| 指标 | 目标 |
|------|------|
| 引脚红线拦截率 | 100%（Flash/input-only/越界/重复） |
| 生成工程编译通过率 | ≥ 90% |
| HIL smoke 通过率 | ≥ 90%（3 块板） |
| 回归稳定性 | 同一固件 20 次回归无偶发失败 |
| 失败定位 | 100% 能归因到生成/校验/编译/烧录/HIL |
| 证据完整度 | 每次运行都有代码、日志、设备指纹、测试结果 |

---

## 二、现状解读：四个工程

### 2.1 esp-rag（知识层）

**定位**：ESP32 文档与源码的 RAG 问答服务，不生成代码、不校验引脚、不编译、不烧录。

| 维度 | 现状 |
|------|------|
| 检索 | ChromaDB 稠密向量 + BM25 混合 + hex 增强 + cross-encoder 重排 |
| 文档库 | 1,948 文档 / 23,301 chunks（ESP32、ESP32-S3 强；C3/C6/S2/H2 基本缺失） |
| 代码库 | 8,980 文档 / 182,632 chunks（116 个示例工程） |
| 语料 | ALIENTEK DNESP32S3、Waveshare、Freenove、Espressif PDF、Arduino UNO |
| 模型 | bge-base-en-v1.5（768d）+ MiniLM cross-encoder，纯 CPU |
| LLM | DeepSeek 或任意 OpenAI 兼容端点 |
| 接口 | CLI `agent.py --raw`、MCP 3 工具、HTTP `/api/search` `/api/chat`、Gradio、Python `rag_api.search` |
| 评测 | 47 问：baseline 63.8% → RAG 78.7%，引用率 47/47，平均 11.8s |
| 强项 | errata、寄存器、datasheet 细节、DNESP32S3 示例代码 |
| 关键缺口 | 无 C3/C6 文档；MCP 返回 prose；文档称"无需 LLM"但 CLI/MCP 实际需要；table chunk 生成后被丢弃；weight 未参与排序；无代码生成/引脚校验/编译/烧录/HIL |

**可复用**：RAG 内核、双库索引、eval 框架、HTTP/MCP/CLI 接口、增量构建。

### 2.2 三个技能工程

| 工程 | 定位 | 可直接复用 | 主要缺口 |
|------|------|-----------|----------|
| **ESP32-AI-Agent-Skill** | 单技能 + 引脚校验 + 代码骨架生成 | 代码生成器、ABC 契约、双框架 | 仅 5 变体脚本；无 CLI/MCP/hook；无编译验证 |
| **esp32-agent-skills** | 659 篇决策文档 + 10 个检查器 | 广域知识、检查器、证据分级、案例库 | 引脚仅 3 SoC；无代码生成；无运行时强制 |
| **esp32-claude-workbench** | Python 分析核心 + CLI/MCP + 11 技能 + hook | 9 芯片 facts、CLI/MCP、hook、mission/contract、模板 | 无外设代码生成；正则分析；hook 仅单文件 |

---

## 三、互补关系与能力矩阵

| 能力 | AI-Agent-Skill | agent-skills | workbench | esp-rag | 合并后归属 |
|------|:---:|:---:|:---:|:---:|------|
| 代码生成 | 有 | 无 | 无 | 无 | `codegen/` |
| 引脚校验 | 有 | 有 | 有 | 无 | `facts/` + `validate/` |
| 知识检索 | 有（小） | 有（大） | 有（PDF） | 有（RAG） | `knowledge/` |
| 可执行检查 | 有 | 有 | 有 | 无 | `validate/` |
| CLI/MCP | 无 | CLI | CLI+MCP | CLI+MCP | `orchestrator/` |
| 强制拦截 | 生成前 | 无 | hook | 无 | `hooks/` + gates |
| 工程流程 | 无 | 规则/案例 | mission/contract | 无 | `orchestrator/` |
| 编译/烧录/HIL | 无 | 无 | 无 | 无 | **必须新建** |

**结论**：四个工程覆盖"知识 + 事实 + 生成 + 校验 + 交互"，共同缺口是**执行闭环**。新系统核心增量是 `build/`、`device/`、`hil/` 与 `orchestrator/`。

---

## 四、目标系统总体架构

### 4.1 分层架构

```
┌──────────────────────── 用户入口（NL / IDE / CI / HTTP）────────────────────────┐
│  "用 ESP32-S3 + SSD1306(I2C)，点亮并跑回归"                                      │
└──────────────────────────────────┬───────────────────────────────────────────────┘
                                   ▼
┌──────────────── 编排层 Orchestrator（LLM + 状态机 + 策略）───────────────────────┐
│  Intent → Plan(Mission/Contract) → Tool Calls → Gates → Evidence → Report        │
│  失败：分类 → 检索相似案例 → 修复 → 重跑（有界重试）                              │
└───┬──────────┬──────────┬──────────┬──────────┬──────────┬──────────┬────────────┘
    ▼          ▼          ▼          ▼          ▼          ▼          ▼
┌────────┐┌────────┐┌────────┐┌────────┐┌────────┐┌────────┐┌──────────────┐
│knowledge││ facts  ││codegen ││validate││ build  ││ device ││  HIL/回归     │
│ esp-rag ││9 chips ││AI-Agent││ 三合一  ││PIO/IDF ││esptool ││pytest-embedded│
│docs+code││boards  ││+模板   ││规则引擎 ││matrix  ││serial  ││+ board farm  │
└────┬───┘└───┬────┘└───┬────┘└───┬────┘└───┬────┘└───┬────┘└──────┬───────┘
     └────────┴─────────┴─────────┴─────────┴─────────┴──────────────┘
                                   ▼
                 ┌──────────────────────────────────────┐
                 │ Evidence Store（SQLite + artifacts） │
                 └──────────────────┬───────────────────┘
                                    ▼
                 反馈：失败案例入库 → RAG 可检索 → 规则增强
```

### 4.2 设计原则

1. **知识与执行分离**：RAG 只提供带引用的证据；执行交给确定性工具。
2. **单一事实源**：芯片/开发板/引脚只保留一份，三套规则合并。
3. **LLM 编排 + 工具执行**：模型负责规划与解释，编译/烧录/测试结果来自真实工具。
4. **门禁式流水线**：每个阶段有 exit criteria。
5. **证据优先**：结论可追溯到代码、日志、设备与测试记录。
6. **有界自动化**：重试有上限，烧录/删除需显式授权。

### 4.3 关键架构决策（ADR）

| 编号 | 决策 | 理由 |
|------|------|------|
| ADR-1 | 知识层用 esp-rag，不新建索引 | 已具备双库、增量、评测 |
| ADR-2 | 事实层以 workbench 的 9 芯片 JSON 为基底 | 覆盖最全、带 sources |
| ADR-3 | 代码生成复用 AI-Agent-Skill | 已有双框架与契约 |
| ADR-4 | 校验规则三合一，输出统一 schema | 避免结论冲突 |
| ADR-5 | HIL 与 CI 解耦 | 硬件不可用时不阻塞普通 CI |
| ADR-6 | 编排器同时提供 MCP 与 CLI | 兼容 agent 与脚本/CI |

---

## 五、端到端流水线

### 5.1 状态机

```
INTAKE
  │ 解析：目标芯片 / 开发板 / 框架 / 外设 / 约束
  ▼
PLAN            生成 Mission + Implementation Contract
  ▼
RETRIEVE        esp-rag 检索 datasheet/TRM/errata + 示例代码 + 现场案例
  ▼
GENERATE        事实层选引脚 → codegen 生成工程骨架与初始化代码
  ▼
STATIC_GATE     统一引脚校验 + sdkconfig/分区/栈检查
  │  ERROR → 回 GENERATE（不烧录）
  ▼
BUILD_GATE      PlatformIO / ESP-IDF 编译 + 体积/警告检查
  │  失败 → 构建分诊修复 → 重编
  ▼
FLASH           设备发现（串口/VID-PID/flash_id）→ 烧录 → 校验
  ▼
HIL_GATE        pytest-embedded：串口断言、外设自检、复位原因、超时/看门狗
  │  失败 → 分类（引脚/驱动/时序/电源）→ 检索案例 → 修复 → 重跑
  ▼
REGRESSION      多板/多次/边界回归 → 趋势与证据
  ▼
REPORT          通过/失败、证据路径、剩余风险、可提交 PR
  ▼
LEARN           新失败案例写入 casebook → 下次检索/规则增强
```

**当前实现状态**：`PLAN`（启发式）、`RETRIEVE`（esp-rag 适配）、`GENERATE`、`STATIC_GATE`、`BUILD_GATE`、`FLASH` 已落地；`HIL_GATE`、`REGRESSION`、`LEARN` 待做。

### 5.2 重试与熔断

| 阶段 | 最大重试 | 超限动作 |
|------|:---:|------|
| GENERATE / STATIC | 3 | 停止，输出冲突清单与建议 |
| BUILD | 3 | 停止，附编译日志与分诊结论 |
| FLASH | 2 | 停止，检查设备/供电/端口 |
| HIL | 2 | 停止，标记疑似硬件/驱动问题 |
| REGRESSION | 1 | 停止，保留失败样本 |

### 5.3 失败分类

| 类别 | 判定信号 | 处理 |
|------|----------|------|
| 引脚冲突 | STATIC_GATE 报错 | 重新分配引脚 |
| 编译错误 | BUILD 非零退出 | 分诊规则 + 检索相似错误 |
| 烧录失败 | esptool 超时/校验失败 | 检查端口、波特率、供电、Flash 参数 |
| 启动失败 | HIL 无启动日志/复位循环 | 检查 boot 配置、分区、看门狗 |
| 外设失败 | I2C 无 ACK / 读值异常 | 查接线、地址、上拉、时序 |
| 回归退化 | 本次通过率低于基线 | 对比证据，定位变更 |

---

## 六、模块设计

### 6.1 模块职责

| 模块 | 职责 | 主要接口 | 状态 |
|------|------|----------|:---:|
| `orchestrator/` | 解析意图、规划、路由工具、执行门禁、生成报告 | `plan_from_text(request)` | 部分（启发式 planner + CLI） |
| `knowledge/` | 本地知识索引 + esp-rag 检索 | `search_local/search_auto` | 已实现（17 篇本地 + RAG） |
| `facts/` | 芯片/板卡/引脚唯一事实源 | `chip_info/pin_audit/board_info` | 已实现（9 芯片 + 1 board） |
| `codegen/` | 生成工程骨架与协议初始化 | `generate_project_result(spec, chip)` | 已实现（7 类协议 + WS2812/SSD1306/ST7789/BME280/MPU6050，双框架） |
| `validate/` | 引脚/配置/分区/栈检查 | `validate_pinmap(spec, chip)` | 引脚已实现；配置/分区/栈待接 |
| `build/` | 编译与体积检查 | `compile_project(path, framework, docker)` | 已实现（pio/idf.py/Docker） |
| `device/` | 设备发现、烧录、串口监视 | `list_ports/probe_chip/flash/monitor` | 已实现 |
| `skills/` | vendored 技能语料 + 可检索 registry | `list/search/show/explain` | 已实现（737 条） |
| `hints/` | 结构化排障规则与匹配引擎 | `match_text/match_codes/render` | 已实现（42 条） |
| `diagnose/` | 端口/驱动/工具链/日志诊断 | `run_doctor/classify_log` | 已实现 |
| `hil/` | 真机测试与回归 | `run_suite/regression` | 待做 |
| `evidence/` | 证据落库与报告 | `store/report` | 待做 |
| `hooks/` | 编辑/提交前拦截 | PostToolUse / pre-commit | 待做 |

### 6.2 目标目录骨架

```
esp32-agent/
├── orchestrator/
│   ├── state_machine.py
│   ├── planner.py
│   ├── policies.py
│   ├── server.py              # MCP + HTTP
│   └── cli.py
├── knowledge/
│   ├── rag_client.py
│   ├── evidence.py
│   └── corpus/
├── facts/
│   ├── chips/*.json
│   ├── boards/*.json
│   └── pin_rules.py
├── codegen/
│   ├── generators/
│   ├── frameworks/
│   └── templates/
├── validate/
│   ├── pinmap.py
│   ├── sdkconfig.py
│   ├── partitions.py
│   └── stacks.py
├── build/
├── device/
├── hil/
├── evidence/
├── hooks/
└── tests/
```

### 6.2.1 当前 MVP 实际结构（已实现）

```
esp32-agent/
├── pyproject.toml
├── README.md
├── UPSTREAM.md
├── scripts/
│   ├── build_skill_registry.py
│   ├── build_knowledge_registry.py
│   ├── export_to_rag.py
│   └── verify_knowledge.py
├── docs/
│   ├── esp32-agent-architecture.md
│   ├── esp32-agent-capability-matrix.md
│   ├── esp32-agent-codegen-extension.md
│   ├── esp32-agent-codegen-workflow.md
│   ├── esp32-agent-knowledge-integration.md
│   ├── esp32-agent-skills-integration.md
│   ├── esp32-agent-execution-report-spec.md
│   └── anlysis_notes.md
├── examples/
│   ├── specs/
│   │   ├── ssd1306-s3.json
│   │   └── ble-gatt-s3.json        # BLE GATT codegen spec
│   ├── esp-idf/
│   │   ├── ble-gatt/               # ESP-IDF NimBLE GATT
│   │   ├── camera-bringup/         # ESP-IDF 摄像头 bring-up
│   │   ├── chipinfo/               # ESP-IDF 芯片信息
│   │   ├── meminfo/                # ESP-IDF 内存/Flash 自检
│   │   ├── partition-table/        # ESP-IDF 分区表
│   │   ├── webcamera/              # ESP-IDF 摄像头 + SoftAP + MJPEG
│   │   ├── wifi-softap/            # ESP-IDF SoftAP + HTTP
│   │   └── ws2812-orange/          # ESP-IDF WS2812
│   ├── arduino/
│   │   ├── ble-gatt/               # Arduino Bluedroid GATT
│   │   ├── camera-bringup/         # Arduino 摄像头 bring-up
│   │   ├── chipinfo/               # Arduino 芯片信息
│   │   ├── meminfo/                # Arduino 内存信息
│   │   ├── partition-table/        # Arduino 分区表
│   │   ├── webcamera/              # Arduino 摄像头 + SoftAP + MJPEG
│   │   ├── wifi-softap/            # Arduino SoftAP + HTTP
│   │   └── ws2812-orange/          # Arduino WS2812
│   └── generated/                  # 本地生成（gitignored）
├── src/esp32_agent/
│   ├── cli.py
│   ├── models.py
│   ├── facts/
│   │   ├── loader.py
│   │   ├── chips/*.json
│   │   └── boards/esp32s3-devkitc-1.json
│   ├── validate/pinmap.py
│   ├── codegen/
│   │   ├── __init__.py
│   │   ├── capabilities.py
│   │   ├── common.py
│   │   ├── fragment.py
│   │   ├── kinds.py
│   │   ├── arduino.py
│   │   ├── espidf.py
│   │   └── generators/{base,ws2812,ssd1306,st7789,bme280,mpu6050,ble_gatt}.py
│   ├── knowledge/
│   │   ├── rag_client.py
│   │   ├── local.py
│   │   ├── data/registry.json     # 17 篇
│   │   └── corpus/esp32-agent-skills/
│   ├── build/runner.py
│   ├── device/{ports,flash,info,monitor}.py
│   ├── diagnose/{environment,logs}.py
│   ├── hints/{catalog,engine,model}.py + data/hints.json
│   ├── skills/
│   │   ├── registry.py
│   │   ├── data/registry.json     # 737 条（含参考与 skill）
│   │   └── corpus/                # vendored + 自研 skill
│   └── orchestrator/planner.py
└── tests/                         # pytest 全量用例（数量随迭代变化）
```

### 6.3 编排器内部

```
Orchestrator
├── IntentParser        解析 ProjectSpec 与缺失项
├── Planner             生成 Mission/Contract 与工具调用序列
├── ToolRouter          路由到 knowledge/facts/codegen/validate/build/device/hil
├── GateEngine          执行门禁与重试策略
├── EvidenceRecorder    记录每步输入/输出/耗时/日志
└── Reporter            输出结论、证据、剩余风险
```

---

## 七、统一数据契约

```jsonc
// ProjectSpec
{
  "target": "esp32s3",
  "board": "esp32s3-devkitc-1",
  "framework": "espidf",
  "peripherals": [
    {"kind": "i2c", "device": "SSD1306", "addr": "0x3C",
     "pins": {"sda": 8, "scl": 9}}
  ],
  "constraints": {"wifi": true, "psram": false, "supply_mv": 3300}
}

// ValidationReport
{"valid": false,
 "errors":  [{"gpio": 26, "code": "FLASH_PIN", "message": "Flash SPI pin"}],
 "warnings":[{"gpio": 45, "code": "STRAPPING_PIN", "message": "Strapping pin"}],
 "summary": {"pins": 2, "current_ma": 10}}

// BuildResult
{"ok": true, "framework": "espidf", "target": "esp32s3",
 "bin": "build/idf_meminfo.bin", "size": 200528, "warnings": 0,
 "log": "evidence/build/xxx.log"}

// DeviceInfo
{"port": "COM4", "chip": "ESP32-S3", "mac": "68:b6:b3:20:b4:90",
 "flash_size": "16MB", "psram": "8MB", "app_offset": "0x10000"}

// FlashResult
{"ok": true, "command": "esptool ... write_flash @flash_args",
 "cwd": "examples/esp-idf/meminfo/build", "returncode": 0}

// HilEvidence
{"suite": "smoke", "board": "esp32s3-devkitc-1", "ok": true,
 "cases": [{"id": "boot", "ok": true}],
 "serial_log": "evidence/hil/xxx.log",
 "reset_reason": "POWERON"}
```

---

## 八、工具面（MCP / CLI）

### 8.1 MCP 工具（设计目标）

| 工具 | 输入 | 输出 |
|------|------|------|
| `knowledge.search_docs` | `query, top_n, doc_type, chip` | 结构化 chunks |
| `knowledge.search_code` | `query, top_n, chip` | 结构化 code chunks |
| `facts.chip_info` | `target` | 引脚/Flash/PSRAM/USB/JTAG/ADC/strapping |
| `facts.pin_audit` | `pins[], target, board, wifi` | ValidationReport |
| `plan.create_mission` / `plan.contract` | `feature, board, target` | Mission / Contract |
| `code.generate` | `ProjectSpec` | 工程文件 |
| `validate.project` | `path, target` | ValidationReport |
| `build.compile` | `path, framework, target` | BuildResult |
| `device.detect` / `device.flash` / `device.monitor` | `port, path, ...` | DeviceInfo / FlashResult / 串口流 |
| `hil.run` / `hil.regression` | `suite, boards[], repeats` | HilEvidence / RegressionReport |
| `evidence.report` | `run_id` | Markdown/JSON |

> 当前已落地 CLI；MCP 服务是下一步。

### 8.2 CLI（已实现）

```bash
esp32-agent chips
esp32-agent chip esp32s3 --json
esp32-agent plan "ESP32-S3 I2C SSD1306 with WiFi"
esp32-agent validate spec.json --json
esp32-agent generate spec.json -o out --framework arduino
esp32-agent generate spec.json -o out --allow-unsupported
esp32-agent build out --framework arduino
esp32-agent build examples\esp-idf\meminfo --framework espidf --docker
esp32-agent tools
esp32-agent device detect
esp32-agent device detect --probe --port COM4
esp32-agent device info --port COM4
esp32-agent device info --port COM4 --probe
esp32-agent flash out --port COM4 --dry-run
esp32-agent flash out --port COM4 --yes
esp32-agent monitor --port COM4 --baud 115200
esp32-agent knowledge search "GPIO interrupt" --kind docs --source rag --top 5
esp32-agent knowledge search "field failure" --source local --top 5
esp32-agent knowledge search "brownout" --source auto --top 5
esp32-agent explain field-failure-casebook
esp32-agent skills list --limit 10
esp32-agent skills search "flash failure"
esp32-agent skills show esp32-build-fix --full
esp32-agent explain FLASH_NO_PRESENT_PORT
esp32-agent doctor
esp32-agent doctor --json
esp32-agent doctor --build --project examples\esp-idf\meminfo --target esp32s3
esp32-agent troubleshoot --log flash.log --stage flash
esp32-agent troubleshoot --text "Failed to connect" --stage flash

# 规划中
esp32-agent hil ./proj --suite smoke --port COM4
esp32-agent regress ./proj --boards board-a,board-b --repeats 20
esp32-agent report --run latest
```

### 8.3 权限与安全

- `flash`、`erase`、`regress` 需显式 `--yes` 或交互确认。
- 默认只读/只编译，不自动烧录。
- 每次烧录前做 board profile 校验（电压、Flash、PSRAM）。
- 证据不可篡改：追加写 + 哈希。

---

## 九、对四个工程的改造清单

| 工程 | 直接复用 | 必须改造 |
|------|----------|----------|
| **esp-rag** | RAG 内核、双库索引、eval、HTTP/MCP | 结构化 chunk JSON；补 C3/C6/S2/H2；修复 table chunk/weight/RRF/rerank 分数；chip/revision 过滤 |
| **ESP32-AI-Agent-Skill** | 代码生成器、ABC 契约、双框架 | 扩到 9 芯片；board profile；抽成可 import 库 |
| **esp32-agent-skills** | 检查器、案例库、证据分级 | 引脚数据并入统一 facts；检查器统一 schema；去重 |
| **esp32-claude-workbench** | 9 芯片 facts、CLI/MCP、hook、mission/contract、模板 | 规则合并；hook 扩到项目级；新增 build/flash/HIL |

---

## 十、硬件与测试环境

### 10.1 HIL 组成

```
Host (CI / 本地)
  ├─ USB 集线器 / 串口服务器
  ├─ 可编程电源（可选）
  ├─ 继电器/夹具（可选）
  └─ DUT：ESP32 系列开发板
        ├─ UART0 / USB → 串口采集
        └─ 外设：OLED/传感器/回环
```

### 10.2 测试分层

| 层级 | 工具 | 目的 |
|------|------|------|
| L0 语法/静态 | ruff / 编译警告 | 代码质量 |
| L1 主机单测 | pytest | 规则与生成逻辑 |
| L2 编译 | PlatformIO / ESP-IDF | 可构建性 |
| L3 烧录 | esptool | 可部署性 |
| L4 HIL smoke | pytest-embedded | 能启动、外设可用 |
| L5 回归 | pytest-embedded + board farm | 稳定性与退化检测 |

### 10.3 CI 策略

- **无硬件 CI**：L0–L2，每次提交。
- **有硬件 CI**：L3–L5，self-hosted runner + 板卡池。
- **夜间回归**：多板 × 多次，生成趋势报告。
- **证据保留**：至少保留最近 N 次完整 artifacts。

---

## 十一、路线图

| 阶段 | 目标 | 交付 | 验收标准 | 状态 |
|------|------|------|----------|:---:|
| **P0 统一底座** | 事实 + 知识 + 工具面 | `facts/`（9 芯片）、esp-rag 适配、CLI | 同一引脚问题结论一致 | 基本完成（MCP 待做） |
| **P1 生成 + 静态门禁** | NL → 代码 + 校验 + 编译 | `codegen` + `validate` + `build` | 示例工程编译通过；坏引脚 100% 拦截 | 已完成 |
| **P2 烧录 + HIL smoke** | 真机跑起来 | `device` + `hil.run` | 3 块板烧录成功，smoke ≥ 90% | 烧录已完成；HIL 待做 |
| **P3 真机回归** | 可重复回归 | 回归套件 + 证据库 + 趋势 | 20 次回归稳定 | 未开始 |
| **P4 学习闭环** | 越用越准 | 案例入库 + 规则增强 + CI | 新案例可命中；无退化 | 未开始 |

**Skill 整合进度**：S1（registry + hints + doctor）、S2（引脚 hard gate）、S3（737 条可检索）、S4（troubleshoot + 失败自动提示）已落地；S5（MCP + CI drift）待做。

**MVP 建议**：先做 P0+P1（1 块 S3 板 + I2C/GPIO），验证"NL → 代码 → 编译"闭环，再加入 P2 真机。

---

## 十二、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| HIL 需要真实硬件与多板调度 | 进度受硬件限制 | 先单板 smoke；board farm；self-hosted runner |
| 烧录有"变砖"风险 | 硬件损坏 | board profile 校验；GPIO12 红线硬阻断；默认 dry-run；烧录需授权 |
| RAG 覆盖不足（C3/C6 等） | 生成依据不足 | 检索返回"证据不足"；缺文档芯片禁止生成 |
| LLM 生成代码不可靠 | 编译失败/逻辑错误 | 必须过 STATIC + BUILD 门禁 |
| 工具重复/结论冲突 | 用户困惑 | 统一 facts 为唯一事实源 |
| 长流程成本/时延 | 体验差 | 缓存检索与编译；有界重试 |
| 安全与权限 | 误操作 | 烧录/删除显式授权；禁止自动提交 |
| 评测不足 | 质量不可度量 | 建立 codegen/build/HIL 三套评测集 |

---

## 十三、成功指标与度量

| 维度 | 度量方式 |
|------|----------|
| 生成质量 | 编译通过率、首次编译通过率、人工修改行数 |
| 校验质量 | 红线拦截率、误报率、漏报率 |
| 执行质量 | 烧录成功率、HIL 通过率、回归稳定率 |
| 效率 | NL → 首次通过的中位耗时、阶段耗时 |
| 学习效果 | 案例复用率、重复失败率 |
| 可审计性 | 证据完整率、可复现率 |

---

## 十四、结论

> **esp-rag 做"查得准"，三个技能工程做"算得对、写得快、拦得住"，已落地的 build/device 做"编得过、烧得进"，待做的 hil 做"测得下去"**，由 orchestrator 串成"自然语言 → 代码 → 引脚校验 → 编译 → 烧录 → HIL → 真机回归 → 证据/学习"的闭环。

最小可行组合（当前已具备前四段）：**统一 facts + esp-rag 结构化检索 + codegen + 合并校验器 + 编译 + 烧录/监视 + 单板 HIL（待做）**。

---

## 十五、代码复用与借鉴策略

### 15.1 原则

1. 优先复用可执行代码，其次数据与规则，最后文档语料。
2. 只做适配，不深度耦合。
3. 合并而非叠加。
4. 不继承已知缺陷。
5. 许可证与出处可追溯。

### 15.2 逐工程清单

#### ESP32-AI-Agent-Skill

| 借鉴内容 | 位置 | 方式 |
|----------|------|------|
| 数据模型与契约 | `scripts/platforms/base.py` | 移植为 `validate/models.py`，删除 RPi 遗留 |
| 引脚校验流水线 | `scripts/platforms/esp32.py` | 保留检查顺序与严重度 |
| 双框架代码生成 | `_generate_arduino_code` / `_generate_espidf_code` | 移植为 `codegen/` |
| 协议生成器 | I2C/SPI/UART/PWM/ADC/GPIO/1-Wire | 直接复用并补测试 |
| 参考文档 | `references/lvgl/`、`references/waveshare/` | 作为 RAG 语料 |

#### esp32-agent-skills

| 借鉴内容 | 位置 | 方式 |
|----------|------|------|
| 离线检查器 | `tools/pincheck.py` 等 10 个 | 移植进 `validate/` |
| 正例/反例测试 | `.github/workflows/test.yml` | 抄测试策略 |
| 漂移检测 | `gen_manifest.py`、`gen_readme_catalog.py` | 借鉴到 registry/manifest |
| 证据与案例 | `docs/knowledge-base/` | 迁入 RAG 与 hints |
| 工程规则 | `rules/` | 作为 gate 策略 |
| 编译验证示例 | `examples/compiled` | 借鉴"建议 API 必须真编译" |

#### esp32-claude-workbench

| 借鉴内容 | 位置 | 方式 |
|----------|------|------|
| 9 芯片事实 | `data/chips/*.json` | 直接作为 `facts/chips/` |
| 规则引擎 | `pins.py`、`sdkconfig.py`、`partitions.py`、`stacks.py` 等 | 移植进 `validate/` |
| CLI/MCP | `cli.py`、`mcp_server.py` | 复用工具定义与 JSON-RPC 骨架 |
| 强制拦截 | `hooks/pin_guard.py` | 升级为项目级审计 |
| 流程 | `mission.py`、`contract.py`、`doctor.py` | 复用为 plan/validate |
| 模板 | `templates/*` | 作为 `codegen/templates/` |

#### esp-rag

| 借鉴内容 | 位置 | 方式 |
|----------|------|------|
| 检索内核 | `scripts/rag_api.py`、`scripts/main.py` | 作为服务调用，不复制内核 |
| 结构化检索 | `POST /api/search`、`rag_api.search` | 返回 chunk `id/source/section/text` |
| MCP/HTTP | `scripts/mcp/server.py`、`scripts/api/server.py` | 直接接入 |
| 评测 | `scripts/eval/run_eval.py` | 复用评测框架 |
| 语料 | `config.yaml`、`source/`、`source_code/` | 作为 RAG 底座 |

### 15.3 落地方式：vendor + adapter

```
esp32-agent/
├── vendor/                        # 上游代码快照（保留 LICENSE + UPSTREAM.md）
├── src/esp32_agent/
│   ├── facts/                     # 统一 9 芯片 + board
│   ├── validate/                  # 合并规则，统一输出
│   ├── codegen/                   # 移植后的生成器
│   ├── knowledge/rag_client.py    # 调 esp-rag，不复制内核
│   ├── build/ device/ hil/        # 新建
│   └── orchestrator/
└── UPSTREAM.md
```

接口隔离示例：

```python
class PinBackend(Protocol):
    def audit(self, pins: list[PinAssignment], target: str) -> ValidationReport: ...
```

### 15.4 实施顺序

| 顺序 | 动作 | 来源 |
|------|------|------|
| 1 | `facts/`（9 芯片 + board） | workbench + agent-skills 交叉校验 |
| 2 | `validate/`（引脚/分区/栈/配置） | 三套检查器 |
| 3 | `codegen/`（双框架） | AI-Agent-Skill |
| 4 | `knowledge/`（结构化检索） | esp-rag |
| 5 | `build/`、`device/`、`hil/` | 自研 |
| 6 | `orchestrator/` + MCP/CLI + hook | workbench 形态 |
| 7 | 评测：codegen/build/HIL 基线 | agent-skills + esp-rag eval |

### 15.5 许可证与合规

- 三个技能工程与 esp-rag 的 README/LICENSE 标注为 MIT；落地前逐一核对。
- vendored skill 保留原版权与许可声明；`UPSTREAM.md` 记录仓库、commit、文件清单。
- 大体积资产（模型、Chroma 索引、语料）不入库，走 setup/Release 下载。

---

## 十六、使用方式

### 16.1 安装与运行

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
python -m pip install -e ".[dev]"
esp32-agent --version
```

免安装：

```powershell
$env:PYTHONPATH="D:\09.WorkSpace\esp-skills\esp32-agent\src"
python -m esp32_agent.cli --version
```

### 16.2 芯片与规划

```powershell
esp32-agent chips
esp32-agent chip esp32s3
esp32-agent chip esp32s3 --json
esp32-agent plan "ESP32-S3 I2C SSD1306 with WiFi"
```

### 16.3 校验与生成

```powershell
esp32-agent validate examples\specs\ssd1306-s3.json
esp32-agent validate examples\specs\ssd1306-s3.json --json
esp32-agent generate examples\specs\ssd1306-s3.json -o examples\generated\arduino --force
esp32-agent generate examples\specs\ssd1306-s3.json -o examples\generated\espidf --framework espidf --force
```

生成前强制校验：有 ERROR 时拒绝生成并列出原因。

### 16.4 编译

```powershell
esp32-agent tools
python -m pip install platformio
esp32-agent build examples\generated\arduino --framework arduino
esp32-agent build examples\generated\espidf --framework espidf

# 没有本地 IDF 时，用 Docker 官方镜像编译
esp32-agent build examples\esp-idf\meminfo --framework espidf --docker

# 等价的原始 Docker 命令
docker run --rm -v "${PWD}\examples\esp-idf\meminfo:/project" -w /project `
  espressif/idf:release-v5.3 idf.py build
```

默认使用本机 `pio` / `idf.py`；只有显式 `--docker` 才拉起容器。Docker 只负责编译，烧录仍走本机串口。

### 16.5 设备检测与烧录

```powershell
esp32-agent device detect
esp32-agent device detect --json
esp32-agent device detect --probe --port COM4
esp32-agent device info --port COM4
esp32-agent device info --port COM4 --probe
esp32-agent flash examples\esp-idf\meminfo --framework espidf --port COM4 --dry-run
esp32-agent flash examples\esp-idf\meminfo --framework espidf --port COM4 --yes
esp32-agent monitor --port COM4 --framework espidf --path examples\esp-idf\meminfo
```

行为说明：

- `--port auto` 在只有一个串口时自动选择。
- 烧录必须带 `--yes`；否则退出码 2。
- Arduino 走 `pio run -t upload`；ESP-IDF 优先 `idf.py flash`，否则 `esptool @flash_args`（在 `build` 目录执行）。
- `--target` 仅在 esptool 回退路径需要。

### 16.6 知识检索

```powershell
cd D:\09.WorkSpace\esp-rag
docker compose up -d

$env:ESP32_RAG_URL="http://localhost:8000"
esp32-agent knowledge search "ESP32-S3 GPIO interrupt" --kind docs --top 5
esp32-agent knowledge search "gpio_set_level" --kind code --top 5

# 本地知识库（无需 RAG 服务）
esp32-agent knowledge search "field failure" --source local --top 5
esp32-agent explain field-failure-casebook

# 自动：RAG 优先，失败回退本地
esp32-agent knowledge search "OTA rollback" --source auto
```

### 16.7 Skill 检索与排障

```powershell
esp32-agent skills list --limit 10
esp32-agent skills search "usb serial jtag"
esp32-agent skills show esp32-build-fix --full
esp32-agent explain FLASH_NO_PRESENT_PORT
esp32-agent explain esp32-no-serial-port-enumeration-triage
esp32-agent doctor
esp32-agent doctor --json --project examples\esp-idf\meminfo --port COM4
esp32-agent doctor --serial --port COM4
esp32-agent doctor --build --project examples\esp-idf\meminfo --target esp32s3
esp32-agent troubleshoot --log flash.log --stage flash
esp32-agent troubleshoot --text "invalid header: 0xffffffff" --stage boot
```

- build/flash/monitor 失败后自动打印“原因 + 证据 + 命令 + 参考 skill”。
- `doctor` 检查在线/残留串口、IDF/PIO/esptool、工程类型与构建产物。
- 所有 hint 都带 `reference`。

### 16.8 推荐流程

```
plan / 手写 spec
      ↓
validate          引脚/电气红线
      ↓
generate          Arduino / ESP-IDF 骨架
      ↓
build             编译验证
      ↓
device detect     串口/芯片确认
      ↓
flash --yes       烧录
      ↓
monitor           串口观察
      ↓
（待做）HIL / 回归 / 证据
```

### 16.9 当前边界

- 已实现：9 芯片事实、引脚校验、四框架生成（ESP-IDF/Arduino/MicroPython/ESPHome）、编译封装、设备检测、烧录、串口监视、esp-rag 适配。
- 已实现：737 条 registry、42 条 hints、`doctor`、`troubleshoot`、`explain`、失败自动提示、自研 triage skill。
- 已实现：本地知识库 17 篇、`knowledge search --source local|auto|rag`、RAG 导出脚本。
- 未实现：ESPHome P2/P3、MicroPython 相机、HIL、真机回归、Evidence Store、MCP 服务、LLM planner、sdkconfig/分区/栈的完整合并。
- ESP-IDF 生成代码使用 legacy `driver/i2c.h`，在 IDF 5.x 有弃用警告。
- `platformio.ini` 的 board 为映射值，个别板子需手动调整。
- 生成器原理、是否联网取代码、四框架能力边界见 **第十八节**。

### 16.10 常见问题

| 现象 | 原因 / 处理 |
|------|-------------|
| `flashing requires --yes` | 加 `--yes`；只想看命令用 `--dry-run` |
| `PlatformIO ... not found` | `python -m pip install platformio` |
| `idf.py not found` | 先执行 ESP-IDF 的 `export.bat` / `export.ps1`，或用 Docker |
| `docker not found` | 安装并启动 Docker Desktop；或改用本机 ESP-IDF |
| `Docker build currently supports ESP-IDF only` | Arduino 用本机 PlatformIO；`--docker` 仅用于 ESP-IDF |
| `build/flash_args is missing` | 先编译；idf.py flash 或 esptool |
| `no serial port detected` | 装驱动、换数据线、直连电脑、BOOT+RESET |
| `multiple serial ports detected` | 显式传 `--port COMx` |
| `esptool not installed` | `python -m pip install esptool` |
| `esp-rag unavailable` | 启动 esp-rag 或设置 `ESP32_RAG_URL` |
| 烧录后启动循环 | 检查 Flash 容量、board 映射、分区表 |
| monitor 端口占用 | 关闭其他串口工具；`Ctrl+C` 退出 |

### 16.11 已验证示例（meminfo）

- 板卡：ESP32-S3（QFN56）v0.1，16MB Flash，8MB Octal PSRAM。
- 工具链：ESP-IDF v5.3.6（Docker `espressif/idf:release-v5.3`），esptool 5.4.0。
- 实测报告：Flash 16MiB、PSRAM 8MiB、内部堆 free 380339 B、PSRAM 堆 free 8385720 B、总 free heap 8734028 B。
- 烧录端口：原生 USB（VID_303A&PID_1001）枚举为 COM4。

---

## 十七、Skill 整合落地

### 17.1 语料与 registry

- vendored：`esp32-agent-skills` 665 个技能（含 4 个 ESPHome skill + 1 个 HC-SR501 PIR skill）、`esp32-claude-workbench` 11 个技能、`ESP32-AI-Agent-Skill` 参考文档、`esp32-agent` 自研 triage skill。
- registry：**737 条**，由 `scripts/build_skill_registry.py` 生成，运行时不解析 markdown。
- 类型分布：check 73、playbook 96、workflow 76、advisory 434、reference 58。

registry 条目示例：

```json
{
  "id": "esp32-build-fix",
  "source": "esp32-claude-workbench",
  "type": "playbook",
  "description": "Diagnoses and fixes ESP-IDF build, link, CMake/Kconfig ...",
  "path": "skills/corpus/esp32-claude-workbench/esp32-build-fix/SKILL.md",
  "stages": ["build", "flash", "boot", "monitor", "debug"],
  "triggers": ["build", "flash", "fix"]
}
```

查询接口：`list_skills`、`search_skills`、`get_skill`、`read_skill`。

### 17.2 hints 与 doctor

- **42 条 hints**，覆盖 T0（端口/驱动/工具链/Docker）与 T2（build/flash/boot）。
- 新增 `PORT_NOT_ENUMERATED`：区分“完全没有枚举”与“没有可用端口”。
- `doctor` 检查项：`PORT_PRESENT`、`PORT_UNIQUE`、`PORT_PROBE`、`TOOL_IDF`、`TOOL_PIO`、`TOOL_ESPTOOL`、`PROJECT_KIND`、`PROJECT_ARTIFACTS`。
- `doctor --build` 额外检查：`BUILD_ENV_PYTHON`、`BUILD_ENV_IDF`、`BUILD_ENV_IDF_PATH`、`BUILD_ENV_IDF_TOOLCHAIN`、`BUILD_ENV_IDF_TARGET_LIST`、`BUILD_ENV_PIO`、`BUILD_ENV_PIO_PLATFORM`、`BUILD_ENV_ARDUINO_CLI`、`BUILD_ENV_ARDUINO_CORE`、`BUILD_ENV_CMAKE`、`BUILD_ENV_NINJA`、`BUILD_ENV_DOCKER`、`BUILD_ENV_FRAMEWORK`、`BUILD_ENV_FRAMEWORK_TOOLS`、`BUILD_ENV_TARGET`、`BUILD_ENV_CACHE`、`BUILD_ENV_DISK`、`BUILD_ENV_PATH`。
- `doctor --serial` 额外检查：`SERIAL_PORT`、`SERIAL_BOOT_MODE`；下载模式触发 `BOOT_DOWNLOAD_MODE`。
- Windows 额外检测残留 COM 口（PnP `Present=False`）。

### 17.3 自研 skills

`esp32-no-serial-port-enumeration-triage`：

- 触发：完全无 COM、只有幽灵端口、`could not open port`。
- 内容：证据采集、差异表、UART vs USB、BOOT+RST、驱动、probe/flash/monitor 验证。
- 关键经验：`@flash_args` 必须在 `build` 目录执行；Flash/PSRAM 配置要与模块匹配；原生 USB 会重枚举。
- 参考：`skills/corpus/esp32-agent/esp32-no-serial-port-enumeration-triage/SKILL.md`。

`esp32-local-build-environment-readiness`：

- 触发：首次编译、换机器、升级 IDF/PIO、换 target、怀疑 build 缓存。
- 内容：工具版本、IDF_PATH、IDF 工具链/target、PlatformIO 平台、Arduino CLI/core、Python/CMake/Ninja、sdkconfig/cache target、磁盘、路径、Docker 回退。
- 配套命令：`esp32-agent doctor --build --project <path> --target <target>`。
- 参考：`skills/corpus/esp32-agent/esp32-local-build-environment-readiness/SKILL.md`。

`esp32-serial-port-health-check`：

- 触发：检查当前串口、端口存在但异常、无输出、停在下载模式、probe/monitor 冲突。
- 内容：VID/PID/序列号、可打开性、probe、boot mode、最近串口输出、端口占用。
- 配套命令：`esp32-agent device info --port COM4`、`esp32-agent doctor --serial --port COM4`。
- 参考：`skills/corpus/esp32-agent/esp32-serial-port-health-check/SKILL.md`。

### 17.4 自动提示

| 阶段 | 行为 |
|------|------|
| `validate` / `generate` | 引脚红线 → `SPEC_PIN_REDLINE` |
| `build` | 编译/链接/分区错误 → `BUILD_*` |
| `flash` | 端口/下载模式/传输错误 → `FLASH_*` / `PORT_*` |
| `monitor` | 端口占用/无日志 → `PORT_BUSY` / `CONSOLE_NO_LOG` |
| `device detect` | 无端口 → `PORT_NOT_ENUMERATED` / `PORT_GHOST` |

### 17.5 测试

- `tests/test_facts.py`、`test_validate.py`、`test_planner.py`：facts/校验/规划。
- `tests/test_codegen.py`、`test_codegen_capabilities.py`、`test_codegen_p2.py`、`test_codegen_ble.py`：生成器、能力边界、P2 设备、BLE GATT。
- `tests/test_build.py`、`test_build_env.py`：编译封装、构建环境。
- `tests/test_device.py`、`test_serial_info.py`：探测、串口健康、boot mode。
- `tests/test_doctor.py`、`test_hints.py`：doctor、hints。
- `tests/test_skills_registry.py`：技能 registry。
- `tests/test_knowledge_local.py`、`test_knowledge_questions.py`：本地知识库、18 条查询回归。
- `tests/test_cli.py`：CLI 端到端。
- pytest 全量通过（数量随迭代变化）。

### 17.6 后续（S5）

- MCP 工具：`diagnose`、`classify_log`、`explain`、`search_skills`。
- CI drift check：`registry.json` ↔ corpus ↔ hints。
- 更多 T1 检查器（partition/power/stack/sdkconfig）接入 hard gate。
- esp-rag 增量导出与 CI 知识回归。
- Codegen P3/P4：CAN/DAC/Touch/深睡/LVGL/摄像头/音频。

### 17.7 执行报告规范

生成代码、编译、烧录/下载、测试完成后，按 `docs/esp32-agent-execution-report-spec.md` 输出：

- 工程/变更、生成结果、静态校验、编译、烧录、测试证据、复现命令、限制/未验证。
- 编译通过不等于真机验证；未执行项必须明确标注。
- 报告模板和检查清单见规范文件。
- Codegen 扩展方案：`esp32-agent-codegen-extension.md`（capability guard、生成器接口、WS2812 等）。
- 当前代码生成流程：`esp32-agent-codegen-workflow.md`。
- 能力矩阵（模块/平台/Skill 类型/功能/验证状态）：`esp32-agent-capability-matrix.md`。
- 知识库整合记录（本地索引、auto 回退、RAG 导出）：`esp32-agent-knowledge-integration.md`。
- 知识验证脚本：`scripts/verify_knowledge.py`（18 条查询回归 + 自动回退）。

---

## 十八、代码生成原理与能力边界（2026-11-22）

### 18.1 生成流程

```text
spec.json（target/board/framework/pins/devices/params）
  → load_chip/load_board + validate_pinmap
  → capability check（framework 允许的 bus/device）
  → collect_devices（显式 devices + 从 pin 推导 WS2812）
  → 各 DeviceGenerator 生成 CodeFragment / EsphomeFragment
  → 框架 emitter（espidf/arduino/micropython/esphome）拼装
  → GeneratedProject.files + dependencies + references + warnings
  → CLI 写文件
```

关键文件：
- `src/esp32_agent/codegen/__init__.py`：总调度
- `codegen/espidf.py` / `arduino.py` / `micropython.py` / `esphome.py`
- `codegen/generators/*.py`
- `codegen/capabilities.py`
- `validate/pinmap.py`、`facts/`

### 18.2 是否参考网上的代码

**生成时不联网、不抓取网上的代码框架。**

- 模板是仓库内 Python 类/字符串，不是从 GitHub 下载的工程。
- `references` 指向本地 skills 文档，不是在线模板。
- 生成物中的依赖（`espressif/esp32-camera`、`esp-idf-lib/bmp280`、
  Arduino/PlatformIO 库等）在**编译时**由 IDF/PlatformIO/Arduino 安装。
- 例外/背景：
  - MicroPython 的 SSD1306/BME280 驱动是开发时从 MIT 项目 vendor 到
    `codegen/drivers/`，生成时读本地文件（来源见该目录 README）。
  - ESPHome 编译验证使用 Docker 镜像/PlatformIO 工具链；运行时天气/股票
    工程从 API 拉**数据**，不是拉代码。

### 18.3 当前能力范围

| 框架 | 总线 | 器件/功能 | 说明 |
|---|---|---|---|
| **ESP-IDF** | GPIO/I2C/SPI/UART/PWM/ADC/1-Wire | WS2812、SSD1306、SH1106、ST7789、ILI9341、BME280、BMP280、MPU6050、BLE GATT、Touch、Camera | Camera 仅 ESP-IDF |
| **Arduino** | 同上 | 大部分同上；Camera 明确拒绝 | 生成 PlatformIO 工程 |
| **MicroPython** | 同上 | WS2812、OLED/LCD、BME280/BMP280/MPU6050、Touch | P1/P2；WiFi/BLE 是 curated；无 Camera |
| **ESPHome** | 同上 | P1 仅 WS2812 + 总线 | P2/P3 未接入；输出 YAML |

其他事实：
- 4 个框架；11 个 device generator；7 类基础总线。
- 16 个 batch spec 在 ESP-IDF/Arduino/MicroPython 已生成到 16/16/16
  （MicroPython P2/P3 后）；ESPHome P1 生成 8 个。
- 新工程/生成工程直接写 `examples/<framework>/<name>`；共享组件在 `examples/esp-idf/components`；`examples/generated` 仅作临时脚手架，不作为正式位置。

### 18.4 不能生成/不负责的部分

- 应用逻辑：天气、股票、MQTT、HTTP 服务、Webcam 推流、UI/菜单、算法、状态机；
- 复杂驱动/自定义协议：完整 camera pipeline、厂商私有 RF/传感器协议；
- 业务级配置：OTA、安全启动、分区/Flash 加密、功耗管理、生产配网；
- 真实硬件验证：codegen 只保证结构/编译，不保证外设实际工作；
- 字体/图形/复杂显示内容：目前 OLED/LCD 仅做初始化/最小示例文本；
- 任意板级组合：依赖已有 chip/board facts；未知板子需先补 `board.json`。

复杂应用按 ADR-0002 走 **recipe/curated 示例**：如 `webcamera`、
`camera-bringup`、`wifi-softap`、`chipinfo`、`oled-weather`、`oled-stocks`
都是手写/curated，不由生成器产出完整业务代码。

### 18.5 职责分工

- **生成器**：确定性生成本地模板骨架（总线/器件初始化、构建文件、依赖、
  README、校验/references），不生成完整业务。
- **AI 助手**：写业务代码（WiFi、HTTP/API、JSON、UI、状态机、刷新策略），
  负责把需求落成 recipe/curated 示例。
- **验收**：AI 写出的代码同样必须经过编译、烧录、真机验证；不能因为
  “写出来”就标记为已验证。

### 18.6 相关文档

- `ADR-0002`：模板生成器 vs recipe/curated
- `ADR-0004`：批量编译/烧录/冒烟验证
- `ADR-0006`：MicroPython P1–P3
- `ADR-0007`：ESPHome P1
- `docs/esp32-agent-capability-matrix.md`
- `docs/esp32-agent-codegen-rules.md`

---

## 附录 A：当前已实现文件清单

```
esp32-agent/
├── pyproject.toml
├── README.md
├── UPSTREAM.md
├── scripts/
│   ├── build_skill_registry.py
│   ├── build_knowledge_registry.py
│   ├── export_to_rag.py
│   └── verify_knowledge.py
├── docs/
│   ├── esp32-agent-architecture.md
│   ├── esp32-agent-capability-matrix.md
│   ├── esp32-agent-codegen-extension.md
│   ├── esp32-agent-codegen-workflow.md
│   ├── esp32-agent-knowledge-integration.md
│   ├── esp32-agent-skills-integration.md
│   ├── esp32-agent-execution-report-spec.md
│   └── anlysis_notes.md
├── examples/
│   ├── specs/
│   ├── esp-idf/
│   ├── arduino/
│   └── generated/                  # 本地生成（gitignored）
├── src/esp32_agent/
│   ├── cli.py
│   ├── models.py
│   ├── facts/
│   │   ├── loader.py
│   │   ├── chips/*.json
│   │   └── boards/esp32s3-devkitc-1.json
│   ├── validate/pinmap.py
│   ├── codegen/
│   │   ├── __init__.py
│   │   ├── capabilities.py
│   │   ├── common.py
│   │   ├── fragment.py
│   │   ├── kinds.py
│   │   ├── arduino.py
│   │   ├── espidf.py
│   │   └── generators/{base,ws2812,ssd1306,st7789,bme280,mpu6050,ble_gatt}.py
│   ├── knowledge/
│   │   ├── rag_client.py
│   │   ├── local.py
│   │   ├── data/registry.json
│   │   └── corpus/
│   ├── build/runner.py
│   ├── device/{ports,flash,info,monitor}.py
│   ├── diagnose/{environment,logs}.py
│   ├── hints/{catalog,engine,model}.py + data/hints.json
│   ├── skills/
│   │   ├── registry.py
│   │   ├── data/registry.json
│   │   └── corpus/
│   └── orchestrator/planner.py
└── tests/                         # pytest 全量用例（数量随迭代变化）
```

## 附录 B：外部依赖

| 依赖 | 用途 | 是否必需 |
|------|------|:---:|
| Python 3.9+（实测 3.14） | 核心工具与 CLI | 必需 |
| PlatformIO | Arduino 编译与烧录 | 编译/烧录时必需 |
| ESP-IDF | ESP-IDF 编译与烧录 | 编译/烧录时必需 |
| esptool | 芯片探测、IDF 烧录回退 | 可选 |
| pyserial | 串口监视 | 可选（无则回退 pio/idf） |
| esp-rag（ChromaDB + models） | 知识检索 | 可选 |
| pytest-embedded | HIL 测试 | 未来 P2/P3 |
| SQLite | 证据存储 | 未来 P3 |
| MCP SDK 或自实现 JSON-RPC | Agent 接入 | 未来 P0 收尾 |

> Skill 语料、registry、hints 已 vendored 到仓库内，运行时不需要新增依赖。

## 附录 C：术语

| 术语 | 含义 |
|------|------|
| HIL | Hardware-in-the-Loop，硬件在环测试 |
| DUT | Device Under Test，被测设备 |
| Gate | 阶段门禁，未通过不得进入下一阶段 |
| Evidence | 可复现的运行证据（代码/日志/设备/测试） |
| Board farm | 多板卡自动化测试资源池 |
