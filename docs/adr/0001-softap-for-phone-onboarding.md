# ADR-0001: 手机连接场景默认采用 SoftAP

- Status: Accepted
- Date: 2026-11-22
- Related: `examples/esp-idf/wifi-softap`, `examples/esp-idf/webcamera`

## Context

需要"手机连接 ESP32 并访问网页/视频"的示例（Wi-Fi 热点、webcamera）。
若用 STA 模式，ESP32 需要用户路由器的 SSID/密码；环境不可控、演示不可复现。
而需求是"手机连接这个热点"——ESP32 必须作为接入点。

## Decision

需要手机接入的示例/演示，默认使用 **SoftAP**（ESP32 自己当热点）：

- SSID/密码写在示例中（演示默认 `ESP32-S3-CAM` / `12345678`）；
- 内置 DHCP，默认 `192.168.4.1`；
- 生产项目可另加 STA + 配网（BLE/AP 配网）。

## Consequences

- 示例自包含、无需路由器凭据，手机可直接验证。
- 手机连接后无互联网（除非 AP+STA/NAT），iOS 会提示"无互联网"。
- 仅 2.4GHz；SSID/密码硬编码，生产需改密码/配网。
- 与"Wi-Fi station（STA）"术语区分：STA 是连路由器，不是本场景。

## Alternatives

- STA：需要路由器凭据，不可复现；作为生产接入方式保留。
- BLE 配网 + STA：更适合产品，但演示复杂。
- AP+STA/NAT：可给手机提供互联网，但复杂度和功耗更高。

## Evidence

- `examples/esp-idf/wifi-softap`（AP + HTTP）
- `examples/esp-idf/webcamera`（OV2640 + SoftAP + MJPEG）
- 串口证据：`SoftAP ... IP: 192.168.4.1`、DHCP started。
