---
name: esp32-hc-sr501-pir-triage
description: Use when an HC-SR501 or generic PIR motion sensor never triggers, the ESP32 GPIO input stays LOW after waving, motion events are missed, or the PIR output/GPIO/board conflict is unclear. Covers 5V supply, common ground, 30-60s warm-up, delay/sensitivity pots, retrigger jumper, OUT voltage, 5V level shifting, GPIO self-test, pull-up/pull-down, SD/JTAG pin conflicts, and event counting.
license: MIT
version: "1.0.0"
---

# HC-SR501 PIR TRIAGE

## Purpose and decision boundary

Separate four layers when a PIR does not trigger:

1. **Sensor power and warm-up** — HC-SR501 needs ~5 V and 30–60 s;
2. **Sensor output** — OUT should go ~3.3 V HIGH on motion;
3. **Board/GPIO** — correct physical pin, no SD/JTAG/strapping conflict;
4. **Firmware** — input mode, read, debounce/event counting, serial/display evidence.

Do not change code first. A sensor that never changes its OUT voltage cannot be
fixed by GPIO software.

## Required inputs

Record:

- board and target (`board.json`), exact GPIO used (e.g. GPIO40);
- HC-SR501 variant, VCC voltage and supply current capability;
- OUT idle/motion voltage (multimeter) if available;
- warm-up time, delay/sensitivity pot positions, retrigger jumper (H/L);
- GPIO pin mode (`INPUT`, `INPUT_PULLUP`, `INPUT_PULLDOWN`);
- firmware read interval/event logic and serial log;
- whether an SD card, camera, JTAG, or strapping pin shares the GPIO.

Mark missing measurements **unknown**. Do not claim `Verified` from a raw=0 log.

## Engineering model

### HC-SR501 basics

- VCC: usually **5 V** (some 3.3 V variants exist; verify the module).
- OUT: digital push-pull; **HIGH = motion**, LOW = idle.
- On 5 V modules the HIGH level is typically ~3.3 V; it is usually ESP32-safe,
  but verify. A 5 V HIGH must be divided/level-shifted.
- Warm-up: 30–60 s (some units longer); ignore startup events.
- `Delay` pot: output hold time; set minimum while debugging.
- `Sensitivity` pot: range; set maximum while debugging.
- Retrigger jumper: H = repeatable, L = non-repeatable; try H first.
- Motion must cross the detection zones; waving directly against the lens can
  be less reliable than lateral movement.

### GPIO and board conflicts

- ESP32-S3 GPIOs are 3.3 V; never feed 5 V directly.
- Use a common ground between PIR and board.
- On ESP32-S3 camera boards, **GPIO38/39/40 are SD card signals**; do not share
  with PIR if the SD slot is used.
- GPIO39–42 are JTAG (MTCK/MTDO/MTDI/MTMS); they can be GPIO but lose JTAG.
- Check `facts/boards/<id>/board.json` for `reserved`, `headers`, `pin_functions`
  and SD/camera/strapping conflicts.
- Wiring by physical header position is error-prone; verify the GPIO number on
  the board silkscreen/schematic.

## Diagnostic procedure

1. **Power and ground**
   - Measure VCC–GND: should be ~5 V for standard HC-SR501.
   - Confirm PIR GND and ESP32 GND are connected.
   - If using 3.3 V, verify the module is actually a 3.3 V variant.
2. **Warm-up and controls**
   - Wait 30–60 s after power-on.
   - Set delay to minimum, sensitivity to maximum.
   - Set retrigger jumper to H; wave laterally in front of the lens.
3. **Measure OUT**
   - Idle: near 0 V.
   - Motion: should jump to ~3.3 V (or the module's HIGH level).
   - If OUT never changes → sensor/power/warm-up/pots issue, not GPIO code.
4. **GPIO self-test**
   - Disconnect PIR OUT.
   - Jumper GPIO to 3V3: firmware should read HIGH.
   - Jumper GPIO to GND: firmware should read LOW.
   - Also test `INPUT_PULLUP`/`INPUT_PULLDOWN`; if the pin cannot change, the
     GPIO number, board conflict, or firmware is wrong.
5. **Board conflict check**
   - Run `esp32-agent validate <project.json>`.
   - Inspect `board.json` for SD/JTAG/camera/strapping use.
   - If the pin is occupied, move the PIR to a free header GPIO and update the
     project; do not cut/disable board functions blindly.
6. **Level safety**
   - If OUT is 5 V, use a resistor divider (e.g. 1k/2k) or level shifter.
   - Do not rely on the ESP32 clamp; it is not a level shifter.
7. **Firmware evidence**
   - Print raw level periodically, not only on change, while debugging.
   - Count LOW→HIGH transitions; keep a debounce/hold window.
   - Display raw, motion state, event count and uptime.
   - Check that the physical GPIO in code matches the wiring.
8. **Substitution**
   - If possible, test the PIR on another GPIO and/or another board.
   - Swap the PIR/module/cable to separate sensor vs wiring faults.

## Failure branches

| Observation | Likely cause | Next action |
|---|---|---|
| OUT stays 0 V while waving | no 5 V, no warm-up, pots/jumper, defective PIR | fix power, warm up, adjust pots, swap module |
| OUT toggles 0→3.3 V, GPIO stays 0 | wrong pin/wiring, pin mode, board conflict | GPIO self-test, check board profile, change pin |
| GPIO reads 1 but no motion | input pulled up/floating or sensor stuck HIGH | check OUT with meter, set correct pin mode |
| Motion only at very close range | sensitivity pot/range, lens, ambient heat | adjust sensitivity, reposition |
| Output stays HIGH for long time | delay pot too high or retrigger H | reduce delay; understand H/L jumper |
| OUT is 5 V | level incompatibility | divider/level shifter; do not connect directly |
| GPIO40 used by SD card | board-level conflict | use a free GPIO or remove SD usage |
| Events counted during boot | warm-up transient | ignore N seconds after boot |

## Verification plan

- **Idle:** OUT low, firmware raw LOW, display `CLEAR`.
- **Motion:** OUT ~3.3 V, firmware raw HIGH, display `MOTION`, event count +1.
- **Return to idle:** OUT low, display `CLEAR`, count unchanged.
- **Warm-up:** no false event after the documented warm-up window.
- **Level:** measured OUT HIGH within ESP32 input limits.
- **Repeat:** at least 3 motion/idle cycles, with timestamps and raw serial logs.

A single `raw=0` line is only a starting observation, not proof of failure.

## Constraints

- Do not connect a 5 V digital output directly to an ESP32-S3 GPIO.
- Do not disable SD/JTAG/strapping functions without documenting the impact.
- Do not hide a wiring/power fault by adding pull-ups or software retries.
- Do not claim motion detection verified without a HIGH event and screen/serial evidence.
- Keep PIR power and ground separate/clean; avoid sharing a noisy rail.

## Deliverables

- Board/GPIO and PIR model/wiring table.
- VCC, GND, OUT idle/motion measurements.
- Warm-up/pot/jumper settings.
- GPIO self-test result.
- Firmware raw/event serial log and display evidence.
- Root cause, fix and residual risk.

## References

- `examples/arduino/oled-pir` (GPIO40 + SSD1306 reference)
- `facts/boards/yd-esp32s3-coreboard-v1.4/board.json`
- `facts/boards/esp32s3-camera-coreboard-v1.0/board.json` (SD uses GPIO38/39/40)
- `docs/hardware-verification-checklist.md`
- `docs/device-acceptance-gate.md`
