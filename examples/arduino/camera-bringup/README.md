# camera-bringup (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/camera-bringup`.

On the `esp32s3-camera-coreboard-v1.0` (ESP32-S3-EYE compatible pins):
SCCB probe, `esp_camera_init`, sensor ID, 5 JPEG frames.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\camera-bringup
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\camera-bringup
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\camera-bringup
```

## Expected serial output (camera present)

```text
camera bring-up (Arduino-ESP32)
I camera: sccb probe 0x30 reg0x0A: err=0 pid=0x26
I camera: sensor: PID=0x26 VER=0x42 ...
I camera: frame 0: 320x240 len=... bytes fmt=...
...
I camera: camera bring-up OK
```

## Hardware status

On the current test board (2026-11-22), the camera did **not** respond on SCCB:
both this Arduino port and `examples/esp-idf/camera-bringup` fail with
`ESP_ERR_NOT_SUPPORTED` / `Detected camera not supported`. Compile and flash
pass; the camera path is `Unverified` until the camera FPC/connector and 3.3 V /
1.2 V rails are checked. Reseat the camera module and retry.
