# esp32-agent — Agent Instructions

## Repo scope (strict)

- Only **modify and commit files inside this repository** (`esp32-agent`).
- Do **not** modify or commit sibling repos (`ESP32-AI-Agent-Skill`,
  `esp32-agent-skills`, `esp32-claude-workbench`) unless the user explicitly
  asks for that repo in that turn.
- The installed skill at `~/.config/opencode/skills/esp32` is outside git; leave
  it alone unless explicitly requested.

## Examples layout (strict)

- New or generated projects go directly under `examples/<framework>/<name>/`:
  `examples/esp-idf/`, `examples/arduino/`, `examples/micropython/`, `examples/esphome/`.
- ESP-IDF shared components live only in `examples/esp-idf/components/`.
- Do not use `examples/generated/` as a committed example location.
- Every committed project needs `README.md` and `project.json`; do not overwrite an
  existing example without review.

## Mandatory execution report

For any task that **generates code, validates, builds, flashes, or tests firmware**
in this repo, end the response with the execution report defined in
[`docs/esp32-agent-execution-report-spec.md`](docs/esp32-agent-execution-report-spec.md).

Rules:

- Keep the fixed 9-section order: Project/Changes → Generated Result → Static Validation → Build →
  Flash/Download → Test/Evidence → Repro Commands → Limitations/Unverified → Git Status.
- Use the status words exactly: `Verified` / `Compile passed` / `Flash succeeded` / `Unverified` /
  `Not applicable`. Never report `Compile passed` as `Verified`.
- Only include commands, sizes, ports, MACs and logs that were actually executed
  or observed. Mark everything else `Not executed` / `Unverified`.
- Do not fabricate hardware evidence. "broadcasted" is not "connected".
- Always state the **board model** in section 1 and in the top summary line of
  the report (board name + id from `spec.board` /
  `facts/boards/<id>/board.json`). If the board is unknown, write `unspecified`.
  The `validate` output and generated `README.md` also show a `Board:` line.

## Section 5 — flash/download interaction (required)

If flashing is **not executed, not verified, failed, or the chip/port is not
detected**, section 5 must not stop at `Unverified`. It must:

1. State what is missing (port busy / not in download mode / no device).
2. Give concrete download-mode steps for the board (default ESP32-S3 DevKitC-1):
   - Hold **BOOT** (GPIO0) → tap **RST/EN** → release **BOOT**;
   - success = `waiting for download` appears on the serial monitor;
   - or rely on auto-reset (`idf.py` / esptool `--before default_reset`).
3. Give the exact retry command.
4. **Pause and ask the user to confirm** the board is in download mode before
   retrying. Do not retry in a loop on your own.

If the port is held (`access denied`), first tell the user to close
the process occupying `COMx` (e.g. a leftover `*-agent monitor`), then retry.

## Device acceptance gate (required)

A device/feature is **not done** until it passes
[`docs/device-acceptance-gate.md`](docs/device-acceptance-gate.md):

- G1 compile, G2 flash/boot, **G3 hardware functional evidence**, G4 failure modes,
  G5 docs.
- `Compile passed` is not `Verified`; no hardware evidence => `Unverified`, not done.
- Use [`docs/hardware-verification-checklist.md`](docs/hardware-verification-checklist.md)
  for power / XCLK / PWDN-RESET / bus scan.
- Record the acceptance template in the device README or
  `docs/acceptance/<device>-<board>.md`.

Architecture decisions live in [`docs/adr/`](docs/adr/).

## Repro commands

Prefer the repo conventions: `esp32-agent validate|build|flash|monitor`,
and Docker `espressif/idf:release-v5.3` for builds.
