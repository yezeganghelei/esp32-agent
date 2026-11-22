# Serial port health check reference

## Commands

```powershell
esp32-agent device detect
esp32-agent device info --port COM4
esp32-agent device info --port COM4 --probe
esp32-agent doctor --serial --port COM4
```

## What `device info` reports

| Field | Meaning |
|-------|---------|
| Port | COM name |
| Present | port exists in the OS |
| VID:PID | `303A:1001` = Espressif native USB-Serial/JTAG |
| Serial | USB serial number / MAC |
| Openable | a second open attempt succeeded |
| Chip | from `esptool flash_id` with `--probe` |
| MAC | from `esptool flash_id` with `--probe` |
| Boot | ROM line, e.g. `boot:0x8 (SPI_FAST_FLASH_BOOT)` |
| State | `application` / `download` / `unknown` |
| Recent lines | last few serial lines (if any) |

## Boot-mode mapping

```
boot:0x8 (SPI_FAST_FLASH_BOOT)   -> application should run
boot:0x0 (DOWNLOAD(USB/UART0))   -> ROM download mode
waiting for download             -> ROM download mode
```

## Download-mode recovery

1. Release BOOT.
2. Press RST/EN once.
3. Re-run `device info`.
4. If it still shows `DOWNLOAD`, check:
   - BOOT button stuck or held;
   - GPIO0 pulled low externally;
   - board in a fixture/programmer mode.

## Contention

Never run these at the same time on one port:

- `esptool ...`
- `idf.py monitor`
- `pio device monitor`
- Arduino IDE serial monitor
- a Python `serial.Serial(...)` reader

`device info`, `device info --probe`, `flash`, and `monitor` each need exclusive access.
