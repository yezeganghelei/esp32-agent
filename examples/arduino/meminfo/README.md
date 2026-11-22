# meminfo (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/meminfo`.

Prints flash/PSRAM/heap totals once, then a live heap line every 2 s.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\meminfo
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\meminfo
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\meminfo
```

## Expected serial output

```text
===== ESP32 memory / flash report =====
flash size             : 16777216 bytes (16.00 MiB)
PSRAM initialized      : yes
PSRAM size             : 8388608 bytes (8.00 MiB)
Overall free heap      : ...
Internal heap (MALLOC_CAP_INTERNAL): total=... free=... largest=...
External heap (MALLOC_CAP_SPIRAM): total=... free=... largest=...
=======================================
[live] free heap=... min=...
```

Without `PSRAM=opi`, PSRAM lines report `no/0`.
