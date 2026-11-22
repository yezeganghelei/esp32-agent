# ESP32-Agent Skill 整合方案

> 目标：把 `esp32-agent-skills`（659）、`esp32-claude-workbench`（11）、`ESP32-AI-Agent-Skill`（56 篇参考）整合进 `esp32-agent`，让用户获得可执行检查、上下文提示与可检索知识。
>
> 原则：不是把每篇 skill 都改写成代码，而是按类型分流：**检查、提示、检索、流程、数据**。

## 一、五类 Skill

| 类型 | 特征 | 运行时形态 | 典型 skill | 成本 |
|------|------|------------|------------|:---:|
| A. 确定性检查 | 明确输入/阈值/红线 | `checks/` + hard gate | pin、flash、partition、power、stack、sdkconfig、USB 引脚 | 中 |
| B. 故障 playbook | 症状 → 原因 → 修复 | `hints/` + 日志分类器 | build-fix、flash-failures、boot-mode、crash、log-triage | 低 |
| C. 设计/选型建议 | 权衡、预算、架构 | `explain` + RAG + checklist | 选型、天线、电池、OTA 策略、安全策略 | 低 |
| D. 工程流程 | 步骤、交付物、门禁 | `explain` + 模板 + gate | bring-up、release、test-plan、PR、mission | 中 |
| E. 纯参考/数据 | 事实表、寄存器、datasheet | `facts/` 或 RAG 语料 | pinout、specs、errata、器件档案 | 低 |

## 二、统一 Skill Manifest

构建期把 markdown 编译成 manifest，运行时不解析自由文本。

```yaml
id: esp32-build-fix
source: esp32-claude-workbench
type: playbook
stages: [build, flash, monitor]
severity: error
triggers:
  keywords: ["Failed to connect", "Wrong boot mode", "No serial data received"]
  stages: [flash]
  error_codes: [FLASH_FAILED_CONNECT, FLASH_WRONG_BOOT_MODE]
hint:
  title: 芯片未进入下载模式
  message: 常见于 BOOT 未拉低、错误端口、充电线、驱动缺失或波特率过高。
  actions:
    - 按住 BOOT + 点 RESET 进入下载模式
    - 关闭其他串口工具
  commands:
    - esp32-agent flash out --port COM7 --yes --baud 115200
references:
  - skills/esp32-build-fix/SKILL.md
  - skills/esp32-build-fix/references/flash_failures.md
```

检查型 skill 额外挂实现：

```yaml
id: esp32-pin-safety
type: check
stages: [generate, validate, flash]
check:
  impl: esp32_agent.checks.pinmap:validate
  inputs: [pins, target, board, wifi]
  hard_gate: true
```

## 三、运行时架构

```
skills/corpus/<source>/<skill-id>/     # 全部 vendored（MIT + 出处）
        │  build-time compiler
        ▼
registry.json  ──┬── checks/       A 类：可执行检查（hard gate）
                 ├── hints/        B 类：症状匹配与提示
                 ├── explain index C/D/E 类：引用与检索
                 └── workflows/    D 类：流程模板与门禁
                          │
                          ▼
                    esp-rag 语料（可选）
                          │
   CLI: skills / explain / doctor / troubleshoot / knowledge search
   MCP: diagnose / classify / explain / search（后续）
```

## 四、三个工程的接入方式

| 来源 | 数量 | 接入方式 |
|------|-----:|----------|
| `esp32-claude-workbench/skills` | 11 | 多为 B/D 类：hints + workflows；复用 `buildlog.py`、`crash.py` |
| `esp32-agent-skills/skills` | 659 | 批量分类：A 做检查器，B 做提示，C/E 进 RAG+explain，D 做流程 |
| `ESP32-AI-Agent-Skill/references` | 56 | E 类：RAG + explain；代码生成器继续复用 |
| `esp32-agent` | 自有 | 统一 registry、CLI、MCP |

### 659 个技能的批量分类（启发式 + 人工复核）

| 名称/正文关键词 | 建议类型 |
|------------------|----------|
| `pin`、`gpio`、`strapping`、`pinmux`、`adc-pin` | A |
| `partition`、`flash-layout`、`flash-mode`、`ota-image-size` | A |
| `power`、`battery`、`brownout`、`thermal` | A + C |
| `stack`、`heap`、`psram`、`memory` | A + C |
| `usb`、`uart`、`serial`、`flash`、`boot` | B |
| `crash`、`panic`、`watchdog`、`log`、`debug` | B |
| `arch`、`design`、`selection`、`budget`、`review` | C |
| `test`、`validation`、`factory`、`manufacturing` | D |
| `security`、`secure-boot`、`tls`、`auth` | A + C |
| `ble`、`wifi`、`lora`、`modbus`、`can` | C；协议帧可做 A |

## 五、分批优先级

| 层级 | 范围 | 目标 |
|------|------|------|
| T0 环境与烧录 | 端口、驱动、IDF/PIO、esptool、下载模式 | `doctor` 一次说清 |
| T1 硬红线 | pin、flash、partition、power、stack | hard gate，阻止生成/烧录 |
| T2 故障分诊 | build/flash/boot/crash/log | 失败自动附 hint |
| T3 流程 | bring-up、release、test-plan、PR | 模板 + gate |
| T4 全域知识 | 其余 600+ 技能 | `explain` + RAG 可查 |

## 六、防坑

1. 不运行时解析 markdown：构建期编译成 manifest。
2. 不重复实现：包装 workbench `buildlog/crash`、agent-skills 检查器。
3. 硬约束只来自 facts/checks：LLM 不参与 pin/flash/partition 判定。
4. 规则与技能同版本：CI 做 drift check。
5. 许可证：vendored skill 保留 MIT 与出处，`UPSTREAM.md` 记录。
6. 不自动执行危险动作：erase/eFuse/secure boot 只提示。

## 七、实施阶段

| 阶段 | 内容 | 验收 | 状态 |
|------|------|------|:---:|
| S1 | registry + compiler + `hints.json`（T0/T2）+ `doctor` | 无硬件也能准确提示 | 已完成 |
| S2 | T1 检查器接入 hard gate | 坏引脚/分区 100% 拦截 | 引脚已完成；分区/栈待接 |
| S3 | vendored 全部 skills + `explain` + `skills search` | 任意 skill 可查 | 已完成（731 条） |
| S4 | `troubleshoot --log` + 失败自动提示 | build/flash/monitor 失败带 hint | 已完成 |
| S5 | workflows + MCP + CI drift | 全链路可用 | 待做（MCP/drift） |

## 八、验收指标

- 可发现性：100% vendored skill 能通过 `explain` / `skills search` 命中。
- 可执行性：T0/T1/T2 有单测与样本日志 fixtures。
- 提示质量：已知故障样本命中率 ≥ 90%。
- 一致性：registry ↔ skills ↔ hints 无漂移。
- 安全性：危险命令零自动执行。

## 九、当前落地内容

- `src/esp32_agent/skills/`：731 条 registry、vendored 语料、自研 triage skill。
- `src/esp32_agent/hints/`：42 条规则（含 `PORT_NOT_ENUMERATED`、`TOOL_NO_DOCKER`）。
- `src/esp32_agent/diagnose/`：环境检查、残留串口检测、日志分诊。
- CLI：`skills`、`explain`、`doctor`、`troubleshoot`，并在 build/flash/monitor 失败时自动附提示。
- 知识库：`knowledge/corpus`（17 篇）、本地检索、`--source auto` 回退、`export_to_rag.py`。
- 自研 skill：
  - `esp32-no-serial-port-enumeration-triage`（完全无枚举、幽灵 COM、BOOT+RST、原生 USB/UART 选择）。
  - `esp32-local-build-environment-readiness`（IDF/PIO/Arduino/target/cache/磁盘/路径预检）。
  - `esp32-serial-port-health-check`（VID/PID、可打开性、probe、boot mode、端口占用）。
- 配套命令：`device info`、`doctor --serial`、`doctor --build`。
- 测试：120 个 pytest 用例通过。

后续：把更多 T1 检查接入 hard gate，补 MCP 工具与 CI drift。
