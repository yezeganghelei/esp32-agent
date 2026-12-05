---
name: esp32-serial-port-health-check
description: Use when checking the current serial port, when a port exists but behaves unexpectedly, or when the board appears stuck in download mode. Inspects port metadata (VID/PID/serial), openability, optional esptool probe, boot-mode line, recent serial output, and probe/monitor contention before flashing or monitoring.
license: MIT
version: "1.0.0"
---

# ESP32 Serial Port Health Check

## Purpose and decision boundary

This runbook checks the **current state of one serial port** on the host. It answers:
is the port present, is it openable, which chip is behind it, is the chip running the
application or sitting in ROM download mode, and is another process holding the port.

It does not replace:

- `esp32-no-serial-port-enumeration-triage` when there is **no port at all**;
- `serial-log-capture-and-baud-forensics` for protocol-level log/baud analysis;
- `esp32-build-fix` for actual flash write errors.

Use it when:

- the user asks "check the serial port" / "check the current port";
- a COM port exists but cannot be opened;
- there is no serial output;
- the log shows `boot:0x0 (DOWNLOAD(USB/UART0))` or `waiting for download`;
- `esptool` and `monitor` collide on the same port.

## Required inputs

- Port name (`COM4`, `/dev/ttyACM0`, ...) or `auto`.
- Board/module and expected target.
- Whether another monitor/IDE may be open.
- Baud rate (default 115200).
- Last known state: application running, just flashed, or manual BOOT+RST.

## Checks

### 1. Presence and identity

```powershell
esp32-agent device detect
esp32-agent device info --port COM4
```

Record:

- device name and description
- VID:PID (`303A:1001` = Espressif native USB-Serial/JTAG)
- serial number / MAC
- PnP status (`OK`, `Unknown`, `Present=False`)

### 2. Openability

`device info` opens the port briefly. A port that exists but cannot be opened is
usually held by another monitor/IDE, or the COM number is wrong.

### 3. Chip probe (optional)

```powershell
esp32-agent device info --port COM4 --probe
```

`--probe` runs `esptool flash_id` and reports chip type, MAC and flash size. Probing
uses the port, so do not run it concurrently with a monitor.

### 4. Boot mode and recent output

`device info` reads a short serial window and looks for the ROM line:

```
boot:0x8 (SPI_FAST_FLASH_BOOT)      -> normal boot
boot:0x0 (DOWNLOAD(USB/UART0))      -> download mode
waiting for download                -> download mode
```

If the port is silent, check baud and console routing before blaming the firmware.

### 5. Contention

A port can only be owned by one process. `esptool`, `idf.py monitor`, `pio device
monitor`, Arduino IDE and a Python script all compete for the same COM port.

Symptom: `could not open port ... busy or doesn't exist`, or a probe fails only when a
monitor is open.

## Procedure

1. Find the port and its VID/PID.
2. Run `device info`; record openability and boot mode.
3. If in download mode:
   - release BOOT;
   - press RST/EN once (do not hold BOOT);
   - read again.
   - If it still enters download mode, check GPIO0 / BOOT button / external pull.
4. If the port is busy, close other monitors and retry.
5. If the port is silent, confirm the console config and baud.
6. Only after the port is healthy, flash or monitor:

   ```powershell
   esp32-agent flash <project> --framework espidf --port COM4 --yes
   esp32-agent monitor --port COM4 --framework espidf --path <project>
   ```

## Failure analysis

| Symptom | Likely cause | Next check |
|---------|--------------|------------|
| No port in `device detect` | cable/hub/power/driver | enumeration triage |
| Port present, cannot open | another monitor owns it, wrong COM | close tools, re-check |
| Openable, no output | wrong baud, console routed elsewhere | 115200, `CONFIG_ESP_CONSOLE_*` |
| `boot:0x0 (DOWNLOAD...)` | BOOT/GPIO0 low at reset | release BOOT, RST, check pull |
| `waiting for download` | ROM download mode | same as above |
| Probe fails only with monitor open | port contention | close monitor |
| Native USB port vanishes after reset | re-enumeration or crash | re-run `device detect` |

## Verification plan

- `device info` shows the expected VID/PID and an openable port.
- `--probe` returns the expected chip and MAC.
- Boot line is `SPI_FAST_FLASH_BOOT` (not `DOWNLOAD`).
- A short serial window shows the application output.
- `doctor --serial --port COM4` reports no `error`.

## Review checklist

- [ ] Port, VID/PID, serial number recorded.
- [ ] Openability tested without a concurrent monitor.
- [ ] Probe and monitor were not run at the same time.
- [ ] Boot mode line captured and classified.
- [ ] Download mode handled by releasing BOOT and pulsing RST.
- [ ] Baud and console routing checked before blaming firmware.
- [ ] No erase/eFuse/brownout changes used as a serial shortcut.

## References

- [Health-check reference](reference/health-check.md)
- Related skills: `esp32-no-serial-port-enumeration-triage`,
  `usb-cdc-uart0-flashing-path-audit`, `esp32-usb-serial-jtag-debug`,
  `serial-log-capture-and-baud-forensics`, `esp32-boot-mode-qualification`.
- ESP-IDF USB Serial/JTAG: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/usb-serial-jtag-console.html
