# webcamera (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/webcamera`.

OV2640 + SoftAP + HTTP/MJPEG on the `esp32s3-camera-coreboard-v1.0`:
`http://192.168.4.1/` (page), `/stream` (MJPEG), `/capture` (single JPEG).
SSID `ESP32-S3-CAM`, password `12345678`, channel 6.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\webcamera
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\webcamera
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\webcamera
```

## Test

Join Wi-Fi `ESP32-S3-CAM` / `12345678`, then open `http://192.168.4.1/`.
Serial should show `SoftAP IP: 192.168.4.1`, `HTTP server: ...`, and
`webcam running; clients=N`.

If the camera is unavailable, the sketch still starts AP/HTTP and returns
`503 camera unavailable` from `/stream` and `/capture`.

## Hardware status

On the current test board (2026-11-22), the camera did not respond on SCCB
(`ESP_ERR_NOT_SUPPORTED`); the ESP-IDF webcamera/camera-bringup fail the same
way. AP/HTTP starts normally; camera stream is `Unverified` until the camera module
is reseated/checked.
