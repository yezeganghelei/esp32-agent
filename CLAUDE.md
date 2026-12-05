# Using esp32-agent with Claude

`esp32-agent` is a natural-language ESP32 development agent. Describe the feature
you want and it plans the project, generates code, builds it, flashes the board and
diagnoses failures. It supports **ESP-IDF, Arduino, ESPHome and MicroPython** on
ESP32 / ESP32-S2 / S3 / C3 / C6 boards.

> **Use Claude Code** (terminal, desktop app, or IDE extension) for hardware work.
> Claude.ai web chat can write code but cannot access your serial port, so it cannot
> build, flash or monitor a real board.

## 1. Get Claude access (registration)

Pick one:

- **Claude subscription (recommended)** - create an account at <https://claude.ai>
  and choose a paid plan at <https://claude.com/pricing> (Pro / Max / Team /
  Enterprise). Claude Code requires a paid plan or an API account.
- **Anthropic Console (API, pay-as-you-go)** - sign up at
  <https://platform.claude.com>, create an API key, and export `ANTHROPIC_API_KEY`
  before starting Claude Code.
- Third-party providers (Amazon Bedrock, Google Vertex AI) are supported by the
  terminal CLI; see the official docs.

Official docs: <https://code.claude.com/docs/en/overview>

## 2. Install Claude Code

macOS / Linux / WSL:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Windows PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Windows CMD:

```bat
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd
```

Alternatives: `brew install --cask claude-code` (macOS) or
`winget install Anthropic.ClaudeCode` (Windows).

Verify with `claude --version`; run `claude doctor` if the command is not found or
something is broken.

## 3. Start Claude Code in this repository

```bash
git clone <your-repo-url> esp32-agent
cd esp32-agent
claude
```

On first use Claude Code asks you to log in (`/login`) or to approve
`ANTHROPIC_API_KEY`.

Claude Code reads `CLAUDE.md` (this file) at the start of every session, and
`AGENTS.md` for repository conventions.

## 4. Install the Python agent

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
esp32-agent --version
```

Without installing, point `PYTHONPATH` at `src`:

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m esp32_agent.cli --version
```

## 5. Give Claude the skills

The repo ships **737 indexed skills** under
`src/esp32_agent/skills/corpus/esp32-agent/` (680 `SKILL.md` + 57 reference docs).

**Default - on demand (no setup).** This file tells Claude to look skills up with
the CLI before improvising:

```bash
esp32-agent skills search "flash failure"
esp32-agent skills show esp32-serial-port-health-check --full
```

**Optional - native Agent Skills auto-loading.** Claude Code follows the Agent
Skills standard, so you can expose each skill folder through `.claude/skills/`
(project) or `~/.claude/skills/` (personal). Claude Code loads `SKILL.md` metadata
at start and the body only when the skill is used.

macOS / Linux:

```bash
mkdir -p .claude/skills
for d in src/esp32_agent/skills/corpus/esp32-agent/*/; do
  ln -sfn "$(pwd)/$d" ".claude/skills/$(basename "$d")"
done
```

Windows PowerShell (symlinks need Developer Mode or an elevated shell):

```powershell
New-Item -ItemType Directory -Force .claude\skills | Out-Null
Get-ChildItem src\esp32_agent\skills\corpus\esp32-agent -Directory | ForEach-Object {
  New-Item -ItemType SymbolicLink -Path ".claude\skills\$($_.Name)" -Target $_.FullName -Force
}
```

Restart Claude Code (or run `/reload-skills`), then `/skills` to list them. Do not
commit the `.claude/skills/` symlinks; add `.claude/skills/` to your local ignore
list if needed.

## 6. Toolchain prerequisites (build / flash)

- **ESP-IDF v5.x** with `idf.py` on `PATH` - <https://docs.espressif.com/projects/esp-idf/>
- **PlatformIO** and/or **Arduino CLI** for Arduino projects
- **esptool** for chip probing
- USB-UART driver: CP210x / CH340 / CH343
- Linux: add yourself to the serial group, then re-login:
  `sudo usermod -aG dialout $USER`
- Docker (optional) for ESP-IDF builds: `--docker`

## 7. How to talk to it

Describe the requirement in natural language; do not write code or type toolchain
commands. See the full table in `README.md`. Examples:

| You say | What happens |
|---|---|
| "Using an ESP32-S3 board, generate an ESPHome camera project, then build, flash and debug it." | ESPHome project + `esphome` + boot/log triage |
| "Generate a temperature/humidity sensor feature and show it on the screen, GPIO4." | sensor driver + display + build/flash + read-back |
| "Show a button and some text with LVGL." | LVGL UI + build/flash |
| "Add a webcam feature so I can view the camera stream on my phone; ESP32-Camera board." | camera project + MJPEG server + build/flash |

## 8. What happens under the hood

```
plan -> validate -> generate -> build -> flash -> monitor -> diagnose
```

Useful commands (Claude runs these for you):

```bash
esp32-agent plan "ESP32-S3 I2C SSD1306 with WiFi"
esp32-agent validate spec.json --json
esp32-agent generate spec.json -o out --force
esp32-agent build out --framework espidf --docker
esp32-agent device detect
esp32-agent flash out --port COM4 --yes
esp32-agent monitor --port COM4 --baud 115200
esp32-agent doctor
esp32-agent troubleshoot --text "<log>" --stage build
esp32-agent explain FLASH_NO_PRESENT_PORT
```

## 9. Rules Claude follows in this repo

- Confirm with the user before touching hardware; flash only with `--yes` after approval.
- Never commit `secrets.h`, `wifi_config.h`, `.env`, API keys or WiFi credentials.
- Prefer the `esp32-agent` CLI over hand-editing build files.
- Look up the matching skill before improvising (`esp32-agent skills search/show`).
- Follow `AGENTS.md` for repository layout and the execution-report format.

## 10. Troubleshooting

- `claude doctor` - installation, PATH and settings issues.
- `esp32-agent doctor` / `esp32-agent doctor --serial --port COM4` - toolchain, ports, drivers.
- Serial port busy - close other monitors/IDEs.
- On Windows, flash on the board's `COM`/`UART` port (CH343/CP210x), not the native USB port.

## Official links

- Claude Code docs: <https://code.claude.com/docs/en/overview>
- Claude pricing: <https://claude.com/pricing>
- Agent Skills standard: <https://agentskills.io>
- ESP-IDF: <https://docs.espressif.com/projects/esp-idf/>
- PlatformIO: <https://platformio.org>
- Arduino CLI: <https://arduino.github.io/arduino-cli/>
