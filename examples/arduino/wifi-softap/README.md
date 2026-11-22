# wifi-softap (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/wifi-softap`.

SoftAP `ESP32-S3-AP` / `12345678`, channel 6, HTTP page at
`http://192.168.4.1/`.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\wifi-softap
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\wifi-softap
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\wifi-softap
```

## Test

1. Join Wi-Fi `ESP32-S3-AP` with password `12345678`.
2. Open `http://192.168.4.1/`.
3. Serial should show `SoftAP started`, `SoftAP IP: 192.168.4.1`,
   `HTTP server listening`, then `AP ssid=... clients=N` every 10 s.

## Verified (2026-11-22, COM5)

Serial observed: `SoftAP started ... result=ok`, `SoftAP IP: 192.168.4.1`,
`HTTP server listening on http://192.168.4.1/`. Client-side HTTP was not
automated in this run.
