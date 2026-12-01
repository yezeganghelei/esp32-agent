# ADR-0008: Home Assistant 部署与远程访问（Docker Container，暂不启用 Tailscale）

- Status: Accepted
- Date: 2026-12-01
- Related: `examples/esphome/oled_light/`、`docs/adr/0007-esphome-generation.md`

## Context

- ESPHome 工程 `oled_light` 已改成可接入 HA 的版本（`wifi:` + `api:` Noise 加密 +
  `ota:`），设备上线于局域网 `192.168.3.231`（主机名 `oled-light.local`，API `:6053`）。
- 运行环境是一台 Windows 主机，已安装 Docker Desktop（Linux 容器引擎可用）。
- `ghcr.io` 在本网络直连拉取失败（EOF），需用国内镜像。
- HA Container 版没有 Supervisor / Add-ons；ESPHome 通过 HA 内置集成接入，不需要插件。
- 目标是先用手机在同一局域网访问 HA；远程（外网）访问暂不做。

## Decision

1. **用 Docker 部署 HA Container 版**（非 HAOS 虚拟机、非 Core pip 安装）。
   - 镜像经国内源 `ghcr.nju.edu.cn/home-assistant/home-assistant:stable` 拉取。
   - `--restart unless-stopped`、`-p 8123:8123`、`-e TZ=Asia/Shanghai`。
   - 配置持久化到 `D:\09.WorkSpace\homeassistant\config`。
2. **接受 Container 版限制**：无 Add-ons / Supervisor；镜像更新需手动
   `docker pull` 后重建容器。
3. **接入方式**：HA 的 ESPHome 集成按 **IP** 添加（`192.168.3.231`），
   因 Docker 网络通常收不到设备 mDNS 广播；设备端 mDNS host 为 `oled-light`。
4. **远程访问：暂缓，先不装 Tailscale。** 当前只支持同一局域网访问
   （手机浏览器或 HA App 打开 `http://192.168.3.183:8123`）。
5. 凭据管理：`secrets.yaml` 不入库（git-ignored），只提交 `secrets.yaml.example`；
   设备 API 使用 Noise 加密密钥，OTA 有密码。

## Consequences

- 离家（移动数据/外网）**目前无法访问 HA**，直到引入 VPN/隧道/云服务。
- 无 Supervisor/Add-ons；需自行维护容器镜像升级。
- 镜像拉取/更新依赖 `ghcr.nju.edu.cn` 镜像可用性。
- Docker 下 mDNS 自动发现不可靠 → 建议在路由器给设备做 **DHCP 静态租约**，
  或始终用主机名/IP 手动添加。
- 安全边界：仅局域网可达；API 加密、OTA 有密码、Wi-Fi 凭据不入库。
- 主机 IP 变化需同步更新手机书签与 HA 配置。

## Alternatives

- **HAOS 虚拟机（VirtualBox/VMware/Hyper-V）**：功能完整、带 Add-ons，但资源占用高；
  当前不需要，暂不采用。
- **现在安装 Tailscale**（免费、跨网访问首选）：可远程访问，被用户明确推迟。
- **Nabu Casa Cloud**（付费云）：免端口映射、自带 HTTPS，暂不采用。
- **端口转发 + HTTPS（Let's Encrypt）/ Cloudflare Tunnel**：需公网 IP 或域名，
  安全配置复杂，暂不采用。

## Evidence

- `docker ps`：`homeassistant ... Up ... 0.0.0.0:8123->8123/tcp`。
- `http://localhost:8123` 与 `http://192.168.3.183:8123` → HTTP 200。
- HA 容器到设备 API：`socket.create_connection(('192.168.3.231',6053))` → `OK`。
- 设备串口：`Connected` / `IP Address: 192.168.3.231` / API `oled-light.local:6053`
  Noise 加密 / mDNS host `oled-light`。
- 未完成（未验证）：在 HA UI 内实际添加 ESPHome 集成并确认实体；
  远程访问未配置。

## Revisit

- 当出现“离家远程查看/控制”需求时，按「Tailscale → Nabu Casa → Tunnel/端口转发」
  顺序重新评估；Tailscale 为默认首选，本 ADR 届时更新状态。
