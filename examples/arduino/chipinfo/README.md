# chipinfo (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/chipinfo`.

Prints chip model/revision/cores/features, CPU/APB/XTAL clocks, flash/PSRAM,
heap, application info, reset reason and MAC addresses.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\chipinfo
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\chipinfo
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\chipinfo
```

`CDCOnBoot=default` keeps `Serial` on UART0 (GPIO43/44 → CH343/COM5).

## Expected serial output

```text
===== ESP32 CHIP INFO =====
chip model         : ESP32-S3 (model=9)
chip revision      : v0.x
cpu cores          : 2
cpu frequency      : 240 MHz
apb frequency      : 80 MHz
xtal frequency     : 40 MHz
flash header       : 16 MB
psram size         : 8 MB
app name           : chipinfo
reset reason       : ...
mac wifi sta       : ...
===========================
```

Values depend on the board; `project.json` targets the YD-ESP32-S3-COREBOARD,
while the same sketch also runs on the camera board.
