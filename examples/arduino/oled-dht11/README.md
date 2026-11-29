# oled-dht11 (Arduino)

DHT11 temperature/humidity + 0.96" I2C OLED (ESP32-S3 16R8N).

## Wiring

| DHT11 | ESP32-S3 |
|---|---|
| VCC | 3V3 (3.3鈥?V) |
| GND | GND |
| DATA | GPIO40 |

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

- DHT11 modules usually include the 10k pull-up on DATA. A bare sensor needs
  a 4.7k鈥?0k pull-up to 3.3V.
- GPIO40 must not be shared with the PIR example; it may also be an SD/JTAG pin on some boards. It avoids the OLED (1/2), RGB LED (48), USB (19/20) and
  UART0 (43/44).

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-dht11
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-dht11
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-dht11
```

## Expected

```text
SSD1306 init OK at 0x3C
DHT11 ready on GPIO40
DHT11 OK: T=24.0 C H=55.0 %
```

OLED:

```text
DHT11  GPIO40
24.0 C
Humidity 55.0 %
Read: OK
OK 1  Fail 0
```

DHT11 is read every 2.5 s; the display redraws every 0.5 s.

## Current test (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- `DHT11 ready on GPIO40`
- `DHT11 read failed` on GPIO40; no valid temperature/humidity yet.
- GPIO40 is also used by the PIR example. If the PIR is still connected to
  GPIO40, disconnect it before testing DHT11 (two push-pull outputs conflict).

The firmware expects **DATA on GPIO40**. If your DHT11 is wired to another GPIO,
change `DHT_PIN` and rebuild. Also verify:
- VCC 3.3 V (or 5 V) and common GND;
- DATA has a 4.7k鈥?0k pull-up (modules usually include it);
- the DHT11 pin order is correct (bare sensor: VCC/DATA/NC/GND);
- GPIO40 is not used by another peripheral.


