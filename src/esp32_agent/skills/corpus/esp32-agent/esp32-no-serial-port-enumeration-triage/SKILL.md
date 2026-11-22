---
name: esp32-no-serial-port-enumeration-triage
description: Use when the ESP32 board does not appear as a COM port at all, only ghost Present=False ports exist, or the flasher reports a missing/busy port before any real connection error. Covers native USB vs UART bridge, cable/port/power/driver checks, BOOT+RST download mode, and first successful flash/monitor verification.
license: MIT
version: "1.0.0"
---

# ESP32 No Serial Port Enumeration Triage

## Purpose and decision boundary

This runbook handles the stage **before** a flasher can talk to the chip: Windows (or the host OS) does not enumerate the board as a serial port. It is not a substitute for the board schematic, the module datasheet, or a USB protocol analyzer. Do not claim the board is healthy because a cable was replaced; record the evidence.

Use it when:

- `esp32-agent device detect` returns no ports.
- Device Manager shows only `Present=False` / `Unknown` COM records.
- `esptool` says `could not open port` or `port is busy or doesn't exist`.
- The board has two USB connectors and it is unclear which one to use.

Do not use it for: valid port but `Failed to connect`, `Wrong boot mode`, or boot loops after flashing; use the flash-failure playbooks for those.

## Required inputs

- Exact board and module marking (e.g. ESP32-S3-DevKitC-1, ESP32-S3-WROOM-1 N16R8).
- Which physical connector is used: `UART`/`COM` (USB-to-UART bridge) or `USB` (native USB-Serial/JTAG).
- Cable type and whether it is known to carry data.
- Whether the board is connected directly to the host or through a dock/hub.
- Power LED state, host USB connect sound, and any Device Manager entry.
- Host OS and driver state (CP210x / CH340 / usbser).

Mark anything unobserved as **unknown**. Do not infer it from the board name.

## Evidence collection

```powershell
# 1. Active ports (pyserial / registry fallback)
esp32-agent device detect

# 2. Espressif native USB, CP210x, CH340, FTDI
Get-PnpDevice -PresentOnly |
  Where-Object { $_.InstanceId -match 'VID_303A|VID_10C4|VID_1A86|VID_0403' } |
  Select-Object Status, Class, FriendlyName, InstanceId

# 3. Ghost records (Present=False) for COM ports
Get-PnpDevice -Class Ports |
  Select-Object Status, Present, FriendlyName, InstanceId
```

A useful negative test is a **replug watch**: snapshot `Get-PnpDevice -PresentOnly`, ask the user to unplug/replug, and compare. If no new instance appears, the host is not seeing the board at all.

## Differential diagnosis

| Evidence | Likely cause | Next action |
|----------|--------------|-------------|
| No power LED | Cable/port not supplying power | Replace cable, try another host port |
| No USB connect sound and no new PnP device | Charge-only cable, dock/hub, wrong connector, dead port | Data cable, direct host port, try the other connector |
| New unknown USB device with VID_10C4 / VID_1A86 | CP210x / CH340 driver missing | Install the vendor driver, replug |
| New device with VID_303A & PID_1001 | Native USB-Serial/JTAG | No driver needed on Win10/11; probe it |
| Only `Present=False` COM3/COM4 | Stale records from a previous session | Remove hidden devices, replug |
| Port exists but cannot open | Another monitor/IDE owns it, or wrong COM number | Close other tools, re-run `device detect` |
| Native USB port disappears after reset | Firmware crashed, disabled USB, or deep sleep | Hold BOOT, tap RESET, release BOOT, replug |

## Procedure

1. **Power and cable first.** Use a cable that is known to carry data, connect directly to the host, and confirm the power LED.
2. **Pick the connector.**
   - `UART`/`COM` (CP210x/CH340): most reliable for first flash; install the bridge driver.
   - `USB` (native USB-Serial/JTAG): no driver on Win10/11; expect the port to re-enumerate on reset.
   - Connect only one at a time; two ports make `--port auto` ambiguous.
3. **Enter download mode** if the port still does not appear: hold BOOT, tap RESET/EN, release BOOT, then replug USB.
4. **Re-run the evidence commands.** If a new PnP device appears, record its VID/PID before touching drivers.
5. **Probe the chip** once a COM port exists:

   ```powershell
   esp32-agent device detect --probe --port COMx
   ```

   Expected on ESP32-S3: `Chip type: ESP32-S3`, a MAC, and the flash ID.

6. **Flash only after the probe succeeds:**

   ```powershell
   esp32-agent flash <project> --framework espidf --port COMx --yes
   esp32-agent monitor --port COMx --framework espidf --path <project>
   ```

## First-flash checks (lessons from the field)

- **Flash size:** if the boot log says `Detected size(16384k) larger than the size in the binary image header(2048k)`, update `CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y` and rebuild. Otherwise the app reports 2MB even on a 16MB module.
- **PSRAM:** `esptool flash_id` may show `Embedded PSRAM 8MB`. Enable `CONFIG_SPIRAM=y`, `CONFIG_SPIRAM_MODE_OCT=y`, `CONFIG_SPIRAM_SPEED_80M=y`; the boot log should then show `Found 8MB PSRAM device` and `SPI SRAM memory test OK`.
- **`@flash_args`:** esptool resolves paths inside `flash_args` relative to its working directory. Run it from the `build/` directory (the agent's `flash` command does this).
- **Native USB re-enumeration:** after flashing, the port may briefly disappear; re-run `device detect` before `monitor`.
- **Do not** erase flash, burn eFuses, or disable brownout as a way to "fix" an enumeration problem.

## Verification plan

- Host sees a **present** port with the expected VID/PID.
- `esptool flash_id` returns the chip type, MAC, flash size and flash type.
- Flash completes and verifies.
- Boot log reaches `app_main` and prints the expected application output.
- For the memory example: `Flash size 16 MiB`, `PSRAM 8 MiB`, non-zero internal/external heap.

## Failure analysis

| Symptom | Questions | Required evidence |
|---------|-----------|-------------------|
| No new USB device on replug | Is the LED on? Is the cable known-good? Direct or dock? | PnP diff before/after, cable/port photo or model |
| Ghost COM only | Was the board seen before? Was it removed while active? | `Present` flag, instance IDs, hidden-device state |
| Port opens then vanishes | Firmware crash or USB disabled? | Boot log, reset reason, `device detect` timeline |
| Wrong chip/MAC | Different board than expected? | `esptool flash_id`, board marking |

## Review checklist

- [ ] Board, module marking, connector, cable and host port recorded.
- [ ] Active ports and PnP `Present` state captured.
- [ ] VID/PID recorded before installing a driver.
- [ ] Download-mode entry (BOOT + RESET) verified.
- [ ] Probe (`flash_id`) succeeds before flashing.
- [ ] Flash size and PSRAM configuration match the module.
- [ ] Boot log reaches `app_main`.
- [ ] No eFuse/erase/brownout changes were made as a troubleshooting shortcut.

## References

- [Decision tree](reference/decision-tree.md)
- ESP-IDF USB Serial/JTAG console: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/usb-serial-jtag-console.html
- ESP-IDF flash/monitor: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/tools/idf-monitor.html
- Related skills: `usb-cdc-uart0-flashing-path-audit`, `esp32-usb-serial-jtag-debug`, `esp32-boot-mode-qualification`, `esp32-build-fix`.
