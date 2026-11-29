# oled-obstacle (Arduino)

IR obstacle avoidance module on **GPIO40** + 0.96" I2C OLED
(ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, 0x3C).

## Wiring

| Obstacle module | ESP32-S3 |
|---|---|
| VCC | 3V3 (3.3–5V) |
| GND | GND |
| OUT | GPIO40 |

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

- Typical FC-51 IR module: **OUT LOW = obstacle**, HIGH = clear.
- Set `OBSTACLE_ACTIVE_LOW` to `0` in the sketch if your module is active-high.
- Power at **3.3 V** to keep OUT within ESP32-S3 input range. If powered at 5 V
  and OUT is 5 V, use a divider/level shifter.
- Do not share GPIO40 with the PIR or DHT11 examples.
- On camera boards GPIO40 may be an SD signal; keep the SD slot unused.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-obstacle
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-obstacle
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-obstacle
```

## Expected

```text
SSD1306 init OK at 0x3C
Obstacle sensor ready on GPIO40 (raw=1, obstacle=0)
Obstacle DETECTED (raw=LOW, events=1)
Obstacle CLEAR (raw=HIGH, events=1)
```

OLED:

```text
IR OBSTACLE  GPIO40
OBSTACLE
Raw: LOW
Events: 1
Uptime: 12s
```

Adjust the module potentiometer until the onboard LED/OUT switches at the
desired distance. Black/angled/soft targets reflect less IR.

## Verified (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- `Obstacle sensor ready on GPIO40 (raw=1, obstacle=0)`
- Obstacle DETECTED/CLEAR and the OLED display were visually confirmed.
- If the module is active-high, set `OBSTACLE_ACTIVE_LOW` to `0`.
