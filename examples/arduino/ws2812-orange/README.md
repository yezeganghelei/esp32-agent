# ws2812-orange

Arduino-ESP32 version of the on-board WS2812 test on **GPIO48**, orange
(`RGB(255,165,0)`).

- Board: ESP32-S3 DevKitC-1, 16MB flash, 8MB octal PSRAM
- Core: `esp32:esp32` 3.3.10
- Uses the built-in `neopixelWrite()` (no external library)
- Serial: UART0 / CH343 (`CDCOnBoot=default`)

## Validate pin

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\arduino\ws2812-orange\project.json
```

## Compile and upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"

& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload -p COM5 --fqbn $fqbn examples\arduino\ws2812-orange
```

## Test

```powershell
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\ws2812-orange
```

Expected:

```
GPIO48 WS2812 set to orange RGB(255,165,0)
LED=orange RGB(255,165,0) uptime=0s
LED=orange RGB(255,165,0) uptime=2s
```

The on-board RGB LED should stay orange.

## Verified (2026-11-22, COM5)

- Serial: `GPIO48 WS2812 set to orange RGB(255,165,0)` and `LED=orange ...`.
- LED visually confirmed orange on the test board.

## Color

In `ws2812-orange.ino`:

```cpp
#define ORANGE_R 255
#define ORANGE_G 165
#define ORANGE_B 0
```

Warmer orange: `255,128,0`; dim orange: `64,40,0`.

## Notes

- `neopixelWrite()` is provided by the ESP32 Arduino core (`esp32-hal-rgb-led.h`).
- If the LED does not light, confirm the board revision really uses GPIO48 for
  the RGB LED.
- If upload cannot open COM5, close any monitor/IDE holding the port.
- If you want logs on the native USB port instead of the CH343, use
  `CDCOnBoot=cdc` and open the corresponding USB Serial/JTAG port.

## Known benign log

After switching between ESP-IDF and Arduino partition layouts, the first boot may
print:

```
E (94) esp_core_dump_flash: Incorrect size of core dump image: ...
```

This is the core-dump reader finding stale data in the coredump partition. It does
not stop the application; ignore it or erase the coredump partition if you want a
clean log.
