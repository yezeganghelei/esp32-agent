# ADR-0005: Arduino 对应工程与待人工确认清单

- Status: Accepted
- Date: 2026-11-22
- Related: `examples/arduino/`、`examples/esp-idf/`、`docs/adr/0004-batch-compile-and-smoke-verification.md`、`docs/esp32-agent-capability-matrix.md`

## Context

`examples/esp-idf/` 下的 8 个示例都已补齐对应的 Arduino-ESP32 工程
（`examples/arduino/<name>`），并完成编译、烧录和可自动化的串口/主机测试。
但部分功能需要真实客户端或外部硬件才能确认，不能在代码仓库内自动完成：

- `wifi-softap`：串口能证明 AP/HTTP server 启动，但页面访问需要手机/PC 加入 AP；
- `camera-bringup` / `webcamera`：当前测试板上摄像头 SCCB 无响应
  （`ESP_ERR_NOT_SUPPORTED`），ESP-IDF 原版同样失败，需检查 FPC/供电；
- `ble-gatt`：已用主机完成扫描/连接/读取/写入；手机 App 交互可作为二次确认；
- `chipinfo` / `meminfo` / `partition-table`：串口输出已通过，人工浏览即可；
- `ws2812-orange`：串口 + LED 目视已通过。

## Decision

1. Arduino 对应工程统一放在 `examples/arduino/<name>`，每个目录包含
   `<name>.ino`、`project.json`、`README.md`，与 ESP-IDF 目录同名。
2. 状态用以下词汇记录，禁止把自动测试等同于完整验收：
   - `编译通过` / `烧录成功` / `串口通过`：构建与启动链路；
   - `已验证`：有串口/主机客户端/目视等真实证据；
   - `未验证`：缺少硬件或客户端证据。
3. **待人工确认项记录在本 ADR**；确认后更新本表、示例 README 和
   `docs/esp32-agent-capability-matrix.md`，不得提前标记 `已验证`。
4. Arduino BLE 使用核心自带的 Bluedroid（IDF 示例是 NimBLE）；
   对当前 GATT profile 功能等价，差异在 README 中说明。
5. 摄像头问题按硬件问题处理，不视为 Arduino 移植回归；
   重插/更换 FPC 或检查 3.3 V / 1.2 V 供电后重测。

## 待人工确认清单

| 工程 | 当前自动化证据 | 待人工确认 |
|---|---|---|
| `wifi-softap` | 串口 `SoftAP started`、`192.168.4.1`、`HTTP server listening` | 手机/PC 加入 `ESP32-S3-AP`，打开 `http://192.168.4.1/`，观察 `clients=N` |
| `camera-bringup` | 编译/烧录成功；当前 `camera init failed: 0x106` | 重插摄像头 FPC/检查供电后，确认 `sensor PID=0x26` 和 5 帧 |
| `webcamera` | 编译/烧录成功；AP/HTTP 启动；当前摄像头 `0x106` | 加入 `ESP32-S3-CAM`，验证 `/`、`/capture`、`/stream`；当前相机端点返回 503 |
| `ble-gatt` | 主机扫描 `ESP32-S3-BLE`、连接、读 `Hello from ESP32-S3`、写入成功 | （可选）手机 App 再确认 |
| `chipinfo` | 串口芯片/PSRAM/MAC 报告通过 | （可选）人工浏览日志 |
| `meminfo` | 串口内存报告 + `[live]` 通过 | （可选）人工浏览日志 |
| `partition-table` | 串口 5 个分区 + `running app` 通过 | （可选）人工浏览日志 |
| `ws2812-orange` | 串口 + LED 目视通过 | 无 |

## Consequences

- 8 个 Arduino 工程已入库/可复现，但 `camera-bringup` / `webcamera` 的摄像头
  功能仍是 `未验证`；`wifi-softap` 客户端 HTTP 仍是 `未验证`。
- 待确认项有明确记录，不会因为“编译/烧录通过”被误报为完整验收。
- 摄像头修复后只需重测两个工程并更新本表；WiFi 客户端确认后同样更新。
- BLE 的 Bluedroid/NimBLE 差异保留在文档中，避免用户误以为协议栈完全相同。

## Alternatives

- 直接把 8 个工程都标为“通过”：无法区分串口启动与真实功能，禁止。
- 等待所有人工确认后再入库：会阻塞可复用的 Arduino 参考实现。
- 只记录在提交信息里：不可检索；ADR 更适合长期跟踪。

## Evidence

- Arduino 工程：`examples/arduino/{ble-gatt,camera-bringup,chipinfo,meminfo,partition-table,webcamera,wifi-softap,ws2812-orange}`
- 编译/烧录：Arduino-ESP32 3.3.10，FQBN `esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc`，COM5。
- BLE：主机扫描到 `ESP32-S3-BLE`（`68:B6:B3:20:B4:91`），连接并读写 `0xFFE1` 成功。
- 摄像头：Arduino 与 ESP-IDF 原版均报 `ESP_ERR_NOT_SUPPORTED`，SCCB 无响应。
- 静态校验/测试：`examples/**/project.json` + `examples/specs/*.json` 全部 `VALID`；`pytest` 全部通过。
