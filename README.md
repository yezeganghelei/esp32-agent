# esp32-agent

Natural-language ESP32 agent MVP: unified chip facts, pin validation, Arduino / ESP-IDF
code generation, build/flash/monitor, a knowledge (RAG) adapter, and a searchable skill
corpus with executable diagnostics.


## Capabilities

Describe the feature you want in natural language; the agent plans the project,
generates code, builds it, flashes the board, and reports test/diagnostic results.
You do not write code or remember toolchain commands.

### Natural language in, working firmware out

| You say | What happens |
|---|---|
| "Using an ESP32-S3 board, generate an ESPHome camera project, then build, flash and debug it." | ESPHome project + `esphome config/compile/upload` + boot/log triage |
| "Using an ESP32-S3 board, light up the LCD." | Display project (pins, driver, init) + build/flash + display checks |
| "Using an ESP32-S3 board, generate a light-sensor project." | Sensor project (ADC/GPIO/I2C) + build/flash + read-back verification |
| "Generate a temperature/humidity sensor feature and show the readings on the screen, GPIO4." | Temp/humidity sensor driver + display on GPIO4 + build/flash + read-back verification |
| "Fetch local weather and show it on a 0.96-inch screen; ESP32-S3, GPIO5/GPIO6." | Wi-Fi HTTP client + 0.96-inch I2C OLED on GPIO5/6 + build/flash + display checks |
| "Fetch current stock quotes and show them on the screen." | Wi-Fi stock API client + display + build/flash + display checks |
| "Show a button and some text with LVGL." | LVGL UI project (display, optional touch) + build/flash |
| "Generate a project that reads a motion sensor and shows it on the screen; ESP32-S3, GPIO6." | Motion/IMU sensor driver + GPIO6 wiring + display + build/flash + read-back |
| "Generate an ESPHome project to light a WS2812 LED on GPIO6 and connect it to Home Assistant." | ESPHome YAML + WS2812 + native API/OTA + upload + HA integration |
| "Add a webcam feature so I can view the camera stream on my phone; ESP32-Camera board." | Camera project + SoftAP/HTTP MJPEG server + build/flash + stream check |

Internally this is `plan -> validate -> generate -> build -> flash -> monitor -> diagnose`.

### Multiple frameworks

One shared spec generates projects for all four targets:

- **ESP-IDF** - native ESP32 project (`CMakeLists.txt` + `sdkconfig.defaults`)
- **Arduino** - Arduino CLI / PlatformIO
- **ESPHome** - YAML
- **MicroPython** - `main.py` (+ `lib/`)

### Hardware knowledge built in

Board profiles, chip facts, reserved/strapping pins and interface capabilities
(I2C / SPI / UART / PWM / ADC / I2S, etc.) are internalized in the repo. The agent
already knows each board's usable pins and constraints, so you do **not** need to
read the hardware manual - just describe the functional requirement.

Supported board profiles live in `src/esp32_agent/facts/boards/` (each folder has a
`board.json` with pins, reserved/strapping pins and interfaces). Current profiles:

- `yd-esp32s3-coreboard-v1.4`
- `esp32s3-camera-coreboard-v1.0`

Chip facts live in `src/esp32_agent/facts/chips/`.

### Ready-made examples

**94** standalone example projects ship in `examples/`, each buildable on its own:

| Framework | Examples |
|---|---:|
| ESP-IDF | 33 |
| Arduino | 31 |
| MicroPython | 18 |
| ESPHome | 12 |
| **Total** | **94** |

### Built-in diagnostics (self-debugging, no external debugger)

- **737** indexed skills in total: **73** board/pin checks, **96** build/flash/boot/debug
  playbooks, **76** test/release workflows, **435** advisory topics, **57** reference docs.
- **46** curated troubleshooting hints, each with concrete actions and commands.
- `doctor`, `troubleshoot`, `explain`, plus automatic hints printed when `build` /
  `flash` / `monitor` fail.

### End-to-end automation

Code generation, compilation, download and debug/diagnosis are automated; the user
only supplies the functional requirement in natural language.

## Install (editable)

```bash
python -m pip install -e ".[dev]"
```

Without installing:

```powershell
$env:PYTHONPATH="$PWD\src"
python -m esp32_agent.cli --version
```

## Using with Claude

Use **Claude Code** to drive the agent end to end (plan, generate, build, flash,
diagnose). See [`CLAUDE.md`](CLAUDE.md) for account registration, installation, and
how to expose the 737-skill corpus to Claude.

## Commands

```bash
esp32-agent chips
esp32-agent chip esp32s3 --json
esp32-agent plan "ESP32-S3 I2C SSD1306 with WiFi"
esp32-agent validate spec.json --json
esp32-agent generate spec.json -o out --force
esp32-agent build out                                  # host pio / idf.py
esp32-agent build out --framework espidf --docker      # explicit Docker fallback
esp32-agent device detect                              # list serial ports
esp32-agent device detect --probe --port COM4
esp32-agent device info --port COM4                    # health: VID/PID, openable, boot mode
esp32-agent flash out --port COM4 --dry-run
esp32-agent flash out --port COM4 --yes
esp32-agent monitor --port COM4 --baud 115200
esp32-agent knowledge search "GPIO interrupt" --kind docs --top 5
esp32-agent knowledge search "field failure" --source local --top 5
esp32-agent knowledge search "brownout" --source auto --top 5
esp32-agent explain field-failure-casebook
python scripts/verify_knowledge.py
python scripts/verify_knowledge.py --rag

# Diagnostics and skills
esp32-agent doctor
esp32-agent doctor --json
esp32-agent doctor --serial --port COM4
esp32-agent doctor --build --project examples\esp-idf\meminfo --target esp32s3
esp32-agent troubleshoot --text "Failed to connect: No serial data received" --stage flash
esp32-agent skills list --limit 10
esp32-agent skills search "flash failure"
esp32-agent skills show esp32-build-fix --full
esp32-agent explain FLASH_NO_PRESENT_PORT
```

## Build

The default build path is the host toolchain:

- Arduino: `pio` / `platformio`
- ESP-IDF: `idf.py`

```powershell
python -m pip install platformio
esp32-agent build out --framework arduino

. C:\Espressif\frameworks\esp-idf-v5.x\export.ps1
esp32-agent build out --framework espidf
```

### Build with Docker (no local ESP-IDF)

Docker is an explicit fallback, not the default:

```powershell
esp32-agent build examples\esp-idf\meminfo --framework espidf --docker
esp32-agent build examples\esp-idf\meminfo --framework espidf --docker --image espressif/idf:release-v5.3 --timeout 1800
```

Equivalent raw command:

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\meminfo:/project" -w /project `
  espressif/idf:release-v5.3 idf.py build
```

`--docker` currently supports ESP-IDF only. If Docker is not installed, the build
returns `docker not found` and suggests installing Docker Desktop or using local
ESP-IDF. Artifacts land in `build/` (including `flash_args`); flashing still uses
the host serial port.

## Flash

```bash
# Arduino project (PlatformIO upload)
esp32-agent flash out --port COM4 --yes

# ESP-IDF project (idf.py flash, or esptool @build/flash_args)
esp32-agent flash out --framework espidf --port COM4 --yes
```

- `--yes` is required; without it the tool refuses to touch hardware (exit 2).
- `--dry-run` prints the command without running it.
- `--port auto` (default) picks the only serial port; pass `--port COMx` when there are several.
- `device detect --probe` needs `esptool`; `monitor` prefers `pyserial` and falls back to `pio`/`idf.py`.
- ESP-IDF esptool fallback runs `@flash_args` from the `build/` directory (handled automatically).

## Skills and diagnostics

The vendored corpus contains 680 `SKILL.md` files plus 57 reference docs, indexed into
`737` registry entries. Skills from the upstream `esp32-agent-skills`,
`ESP32-AI-Agent-Skill` and `esp32-claude-workbench` projects are consolidated under
`skills/corpus/esp32-agent/`; each retains its upstream `LICENSE.txt`. The tool never
parses free-form markdown at runtime; a build
script compiles metadata into `skills/data/registry.json`.

- `skills list/search/show` - browse the whole corpus.
- `explain <code-or-skill>` - show a troubleshooting hint or a skill.
- `doctor` - ports, ghost COM ports, drivers, IDF/PIO/esptool/docker, project artifacts.
- `doctor --build` - Python/IDF/PlatformIO/Arduino CLI/CMake/Ninja versions, `IDF_PATH`,
  IDF toolchain/targets, `espressif32` platform, `esp32:esp32` core, sdkconfig/cache
  target agreement, disk space, path hazards.
- `troubleshoot --log/--text --stage` - classify build/flash/boot logs.
- `build`/`flash`/`monitor` failures automatically print hints with actions,
  commands and a reference to the originating skill.

Original runbooks:

- `esp32-no-serial-port-enumeration-triage` - boards that do not appear as a COM
  port at all (ghost ports, UART vs native USB, BOOT+RST).
- `esp32-local-build-environment-readiness` - pre-build toolchain/target/cache/disk
  readiness; pair with `esp32-agent doctor --build`.
- `esp32-serial-port-health-check` - current port identity, openability, probe,
  boot mode (application vs download), recent output and port contention; pair with
  `esp32-agent device info` and `esp32-agent doctor --serial`.

Rebuild the registry after updating vendored skills:

```bash
python scripts/build_skill_registry.py
```

## Spec format

```json
{
  "target": "esp32s3",
  "board": "esp32s3-devkitc-1",
  "framework": "arduino",
  "wifi": true,
  "pins": [
    {"gpio": 8, "function": "I2C_SDA", "protocol_bus": "i2c", "device": "SSD1306", "direction": "inout", "pull": "external_up"},
    {"gpio": 9, "function": "I2C_SCL", "protocol_bus": "i2c", "device": "SSD1306", "direction": "output", "pull": "external_up"}
  ]
}
```

## Status

- Unified facts: 9 chips (copied from ESP32 Workbench data, with sources).
- Validator: flash, input-only, strapping, PSRAM, USB/JTAG, UART0, ADC2+WiFi, duplicates, I2C/1-Wire pull-ups, current budget.
- Codegen: GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire, plus WS2812, SSD1306, ST7789, BME280, MPU6050 and BLE GATT on both Arduino and ESP-IDF. Unknown protocols are rejected by default or scaffolded with `--allow-unsupported`.
- BLE GATT: device name, 16-bit service/characteristic UUIDs and initial value are configurable.
- Build: wraps host `pio` / `idf.py`, plus explicit ESP-IDF Docker fallback.
- Device: serial-port discovery, optional esptool probe, flashing and serial monitor.
- Flash safety: requires `--yes`, supports `--dry-run`, resolves `--port auto`.
- Knowledge: local index (17 docs) + esp-rag HTTP `/api/search`; `--source local|auto|rag` (`auto` falls back to local).
- Skills: 680 skill files + 57 reference docs, 737 registry entries, 46 curated hints; upstream corpora consolidated under `skills/corpus/esp32-agent/` with per-skill `LICENSE.txt` preserved.
- Diagnostics: `doctor` / `doctor --build`, `troubleshoot`, `explain`, automatic hints on failures.
- HIL / regression / evidence store: not implemented yet.

Full architecture and usage: `docs/esp32-agent-architecture.md` (sections 16-17).  
Capability matrix (modules / platforms / skills / functions / verification): `docs/esp32-agent-capability-matrix.md`.  
Knowledge integration (local index, auto fallback, RAG export): `docs/esp32-agent-knowledge-integration.md`.  
Execution report spec (required after generate/build/flash/test): `docs/esp32-agent-execution-report-spec.md`.

## Attribution

Upstream attribution is retained in each skill's `LICENSE.txt` under
`skills/corpus/esp32-agent/`.
