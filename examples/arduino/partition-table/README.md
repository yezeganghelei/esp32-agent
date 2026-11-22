# partition-table (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/partition-table`.

Enumerates the **active** Arduino partition table and prints the running app.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\partition-table
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\partition-table
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\partition-table
```

## Expected serial output (huge_app)

```text
ESP32-S3 flash partition table (target=ESP32-S3)
label         type  subtype  offset     size       flags
nvs           data  0x02     0x009000   0x005000   --
otadata       data  0x00     0x00e000   0x002000   --
app0          app   0x10     0x010000   0x300000   --
spiffs        data  0x82     0x310000   0x0e0000   --
coredump      data  0x03     0x3f0000   0x010000   --
total 5 partition(s)
running app: app0 @ 0x010000 (size 0x300000)
done
```

The Arduino `huge_app` scheme is used here; it intentionally differs from the
IDF example's custom 16 MB `partitions.csv`.
