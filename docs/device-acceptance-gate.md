# 器件验收门槛（Device Acceptance Gate）

> 版本：v1.0 ｜ 日期：2026-11-22
> 配套：`docs/esp32-agent-execution-report-spec.md`、`docs/hardware-verification-checklist.md`
> 规则：**未通过本门槛的器件/功能，不算完成。**

## 一、为什么需要

"编译通过"只证明能构建，不代表硬件可用。为避免把半验证的器件当完成，所有器件
（Camera/LCD/Sensor/Touch/WS2812/Wi-Fi/HTTP/GPIO…）统一按 G0–G5 验收。

## 二、门槛级别

| 级 | 名称 | 要求 | 状态词 |
|---|---|---|---|
| G0 | Spec/静态 | spec 明确、`validate` 通过、板卡/引脚来源清楚 | `VALID` |
| G1 | 编译 | Docker `espressif/idf:release-v5.3` 编译通过，记录 bin 大小 | `编译通过` |
| G2 | 烧录/启动 | 烧录 Hash 校验、启动日志正常、无复位循环 | `烧录成功` |
| G3 | 硬件功能 | 有真机功能证据（见下表） | `已验证` |
| G4 | 失败模式 | 至少验证：设备缺失、引脚错误、端口占用/下载模式、供电/总线异常 | `已验证`/`未验证` |
| G5 | 文档/追溯 | README 含板卡/接线/命令/预期输出/失败模式；references 完整 | `已完成` |

**完成定义**：G1–G5 全部通过，且 G3 **必须有真机证据**。无硬件时状态只能写
`未验证`，不能算完成。

## 三、器件功能证据（G3）

| 器件 | 最小证据 |
|---|---|
| Camera (DVP) | 传感器 PID（如 OV2640 `0x26`）+ 连续抓帧 `WxH len` |
| LCD (SPI/I2C) | 初始化成功 + 填色/显示测试 + 目视确认（照片） |
| Sensor (I2C) | 地址 ACK + WHO_AM_I/PID + 稳定读数 |
| Touch | 通道↔GPIO 正确 + raw/benchmark 基线 + 触摸触发/释放 |
| WS2812 | 目标颜色 + 目视确认 |
| Wi-Fi SoftAP | 热点广播 + 手机连接 + DHCP/IP |
| HTTP | 手机访问 `/`、`/stream` 或 `/capture` 成功 |
| GPIO/按键 | 电平/边沿可观测（日志或仪器） |

## 四、失败模式（G4）必测项

- **设备缺失/未接**：初始化失败要打印明确错误，不崩溃、不复位循环。
- **引脚错误/板卡不匹配**：`validate` 给出 `BOARD_*` 告警/错误。
- **端口占用/下载模式**：给出可执行的恢复步骤（关闭 monitor / BOOT+RST）。
- **供电/总线异常**：brownout、I2C NACK、SCCB 无 ACK 等要有可诊断日志。
- **越界参数**：非法通道/地址/帧大小/时钟要报错。

## 五、验收记录模板

放到器件 README 或 `docs/acceptance/<device>-<board>.md`：

```markdown
# Acceptance: <device> on <board>
- Spec: <path>
- Validate: VALID / errors / warnings
- Build: <command> -> bin <size>
- Flash: <port> -> Hash verified
- Functional evidence:
  - <serial log / measurement / photo>
- Failure modes tested:
  - [ ] device missing
  - [ ] wrong pin / board mismatch
  - [ ] port busy / download mode
  - [ ] power/bus fault
- Docs: README updated, references listed
- Status: 已验证 / 未验证
- Date / firmware commit: <...>
```

## 六、执行方式

- 每个器件/功能的最终答复必须包含执行报告（9 段），并在"测试/证据"写明 G3 证据。
- 提交/PR 描述里写明验收状态（`已验证`/`未验证`）。
- 无硬件的器件：保持 `未验证`，并在"限制"里列明需要什么证据才能关闭。
- 硬件排查统一使用 `docs/hardware-verification-checklist.md`。

## 七、反模式

- 把 `编译通过` 写成 `已验证`。
- 用模拟/推断代替真机证据。
- 跳过失败模式测试。
- 使用占位引脚/占位路径当真实结果。
- 器件未验证就批量横向扩展。
