# 硬件验证清单（通用）

> 版本：v1.0 ｜ 日期：2026-11-22
> 用途：任何新板/新器件上电前后的通用检查；配合 `docs/device-acceptance-gate.md` 使用。
> 原则：先供电→再复位/时钟→再总线→最后器件功能；每步都要有证据。

## 工具

- 万用表（电压/通断/电流）；示波器或逻辑分析仪（时钟/总线/复位）。
- USB 电流表（可选）；放大镜/手机拍照（排线方向、焊点）。
- `esp32-agent`（validate/flash/monitor --reset）、串口日志。

## 0. 上电前

- [ ] 对照原理图/`board.json` 确认目标板型号、模组、Flash/PSRAM。
- [ ] 目视：FPC/排线方向（pin1）、锁扣、焊点、短路、异物。
- [ ] 确认供电来源（USB 口/外部 5V/3V3），不要用编程器 3.3V 直接带大负载。
- [ ] 关键引脚（strapping、PWDN/RESET、Flash/PSRAM）已知状态。

## 1. 供电（万用表）

- [ ] 5V / 3V3 输入正常，纹波/压降可接受。
- [ ] 摄像头：AVDD≈2.8V、DVDD≈1.2V、DOVDD≈3.3V（以原理图为准）。
- [ ] 关键 LDO（如 AMS1117/XC6206）输入/输出正常。
- [ ] 上电电流合理；Wi-Fi/摄像头突发时无 brownout（`Brownout detector was triggered`）。
- [ ] 大电流负载（摄像头/Wi-Fi）有足够 bulk 电容与供电路径。

## 2. 启动 / 复位 / Strapping

- [ ] EN/CHIP_PU 高；RST 按键可复位。
- [ ] Boot 模式：GPIO0/BOOT 正常；可进入下载模式（`waiting for download`）。
- [ ] Strapping 引脚（S3：0/3/45/46）无异常外部拉拽。
- [ ] 摄像头 PWDN=低（使能）、RESET=高（释放）——若接到 GPIO 需主动驱动。
- [ ] 复位后启动日志正常，无复位循环/看门狗。

## 3. 时钟

- [ ] 主晶振（通常 40MHz）起振。
- [ ] 摄像头 XCLK（常见 20/24MHz）在 P1/模组对应脚可见方波。
- [ ] LCD SPI pclk 在合理范围（如 ≤80MHz），必要时降频验证。
- [ ] 无时钟时先查引脚/IOMUX/LEDC，再查模组。

## 4. 总线扫描

**I2C**
- [ ] 空闲 SDA/SCL 为高（上拉 4.7k）。
- [ ] 扫描 0x08–0x77，记录 ACK 地址；与 spec 地址一致。
- [ ] 多设备无地址冲突；总线速度先 100kHz 再升。

**SCCB（摄像头）**
- [ ] 0x21(GC) / 0x30(OV2640/OV7670) / 0x3C(OV3660/OV5640) 扫描。
- [ ] 读 PID（reg 0x0A）：OV2640=0x26；无 ACK 回到"排线/供电/PWDN/XCLK"。

**SPI / UART**
- [ ] SPI：CS/DC/RST 电平正确；可用回环或读 ID 验证。
- [ ] UART：TX/RX 交叉、波特率一致；回环测试。

## 5. 器件专项

| 器件 | 检查 |
|---|---|
| Camera | FPC 方向 → 供电 → PWDN/RESET → XCLK → SCCB ACK/PID → 抓帧 `WxH len` → 方向(vflip/hmirror) |
| LCD | CS/DC/RST/BL → pclk → 初始化 → 填色/显示 → 颜色顺序/偏移/方向 |
| Sensor | 地址 ACK → WHO_AM_I/PID → 读数稳定 → 量程/速率 |
| Touch | 通道↔GPIO 映射 → raw/benchmark 基线 → 阈值/触发 → 湿气/地平面 |
| WS2812 | 数据脚 → 颜色/亮度 → 目视 |
| Wi-Fi SoftAP | 热点广播 → 手机连接 → DHCP/IP → HTTP 页面 |
| GPIO/按键 | 电平/边沿（日志或仪器）→ 去抖 |

## 6. 失败模式（必须验证）

- [ ] 设备拔掉/未接：明确报错，不崩溃/不复位循环。
- [ ] 引脚接错/板卡不匹配：validate 报 `BOARD_*`；运行时有诊断日志。
- [ ] 端口占用/下载模式：给出恢复步骤（关闭 monitor、BOOT+RST）。
- [ ] 供电不足/总线异常：brownout、I2C NACK、SCCB 无 ACK 可定位。
- [ ] 非法参数（地址/通道/时钟/帧大小）：报错而不是静默。

## 7. 证据与签收

- 串口日志（含版本/板卡/错误）、万用表读数、示波器截图、照片。
- 记录：板卡、固件 commit、工具链、测试日期、环境。
- 状态按验收门：`已验证` / `未验证`；未过不算完成。

## 复用的技能

- `esp32-camera-sccb-probe-failure`（无 ACK/XCLK/供电/PWDN）
- `esp32-camera-pipeline`（帧缓冲/brownout/吞吐）
- `esp32-i2c-bus`（上拉/地址/卡死）
- `esp32-touch-and-input`（触摸/按键）
- `serial-log-capture-and-baud-forensics`（无日志/波特率）
- `esp32-pin-safety`（strapping/Flash/引脚红线）
