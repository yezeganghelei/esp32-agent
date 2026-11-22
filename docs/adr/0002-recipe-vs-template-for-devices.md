# ADR-0002: 器件生成采用「模板生成器」还是「配方/示例」

- Status: Accepted
- Date: 2026-11-22
- Related: `docs/esp32-agent-codegen-rules.md`

## Context

新增器件时有两种落地方式：

1. **模板生成器**：`DeviceGenerator` 拼接 `CodeFragment`，由框架发射器产出工程；
2. **配方/示例**：用厂商组件手写可编译示例，框架只在 board/校验/hints/skills 层接入。

复杂器件（摄像头、webcam、人脸识别）若强行模板化，会变成重写驱动、复制大段初始化，
维护成本高且易错。

## Decision

按以下标准选择：

| 条件 | 选择 |
|---|---|
| 初始化短、跨板复用、易编译测试（GPIO/I2C/SPI/LCD/WS2812/Touch）| **模板生成器** |
| 驱动大、强依赖厂商组件、涉及时序/模型/大分区（Camera/Webcam/ESP-WHO）| **配方/示例** |
| 组合多个子系统（camera+Wi-Fi+HTTP）| **配方/示例** |

模板生成器只生成"接线 + 初始化骨架 + 校验 + references"，驱动交给托管组件；
配方/示例必须在 README 写明接线、命令、预期输出与失败模式。

## Consequences

- codegen 覆盖是**有意的部分覆盖**，不是"全器件模板化"。
- 复杂器件仍能通过 board 校验、hints、skills、验收门获得工程化支持。
- 需要在 `docs/esp32-agent-codegen-rules.md` 持续记录判断标准。

## Alternatives

- 全模板化：维护成本与失败风险高。
- 全手写示例：缺少复用、校验与追溯。
- 直接集成/包装外部框架（如 ESPHome YAML）：适合特定场景，但不作为通用生成路径（见 ADR-0003 之外的许可/漂移风险）。

## Evidence

- 模板：`generators/st7789.py`、`ssd1306.py`、`bme280.py`、`ili9341.py`（专用）、`sh1106.py`（专用）、`bmp280.py`（专用）、`camera.py`（骨架）、`touch.py`
- 配方/示例：`examples/esp-idf/camera-bringup`、`examples/esp-idf/webcamera`、`examples/esp-idf/wifi-softap`
