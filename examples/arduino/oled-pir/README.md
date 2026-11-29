# oled-pir (Arduino)

HC-SR501 PIR motion sensor + 0.96" I2C OLED (ESP32-S3 16R8N).

## Wiring

| HC-SR501 | ESP32-S3 |
|---|---|
| VCC | 5V / VIN (sensor needs 5V) |
| GND | GND |
| OUT | GPIO40 |

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

- HC-SR501 OUT is a digital push-pull output: HIGH = motion, LOW = clear.
- Power the PIR from **5V**; its HIGH output is normally ~3.3V and compatible
  with ESP32-S3. If your module outputs 5V, use a divider/level shifter.
- Allow **30–60 s warm-up** after power-on; ignore the first boot events.
- If the board has an SD card using GPIO40, do not use both at once.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-pir
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-pir
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-pir
```

## Expected

```text
SSD1306 init OK at 0x3C
PIR ready on GPIO40 (raw=0)
PIR MOTION (events=1)
PIR CLEAR (events=1)
```

OLED:

```text
HC-SR501 PIR  GPIO40
MOTION
Raw: HIGH
Events: 1
Uptime: 12s
```

`MOTION`/`CLEAR` redraws immediately on a level change, with a 250 ms fallback;
`Events` counts LOW→HIGH transitions.

If the screen still seems slow, reduce the HC-SR501 **Tx delay potentiometer**
(it holds OUT HIGH after motion), and check warm-up/power/ground. The OLED
itself updates in tens of milliseconds at 400 kHz I2C.

## Verified (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- `PIR ready on GPIO40 (raw=0)`
- After 60 s warm-up: repeated `PIR MOTION` / `PIR CLEAR` with events incrementing
  to 1, 2, 3; OLED `MOTION`/`CLEAR`, raw, events and uptime confirmed.
- If it fails again after a cold boot, verify 5 V supply, common ground, warm-up,
  pots, jumper and that no other module shares GPIO40.
