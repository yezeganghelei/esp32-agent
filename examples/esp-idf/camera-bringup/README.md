# camera-bringup

Bring-up project for the on-board DVP camera on
**esp32s3-camera-coreboard-v1.0** (ESP32-S3-WROOM-1-N16R8).

It initializes the camera using `espressif/esp32-camera`, prints the sensor id
and captures 5 JPEG (QVGA) frames, logging their dimensions and size.

Camera pin map (from the board profile, ESP32-S3-EYE compatible):

| Signal | GPIO | Signal | GPIO |
|--------|------|--------|------|
| XCLK | 15 | PCLK | 13 |
| SIOD (SDA) | 4 | VSYNC | 6 |
| SIOC (SCL) | 5 | HREF | 7 |
| D0 | 11 | D4 | 12 |
| D1 | 9 | D5 | 18 |
| D2 | 8 | D6 | 17 |
| D3 | 10 | D7 | 16 |

PWDN/RESET are not connected to GPIOs on this board (set to -1).

## Build / flash / test

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\esp-idf\camera-bringup\project.json
docker run --rm -v "${PWD}\examples\esp-idf\camera-bringup:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\camera-bringup --framework espidf --port COM5 --yes
esp32-agent monitor --port COM5 --framework espidf --path examples\esp-idf\camera-bringup
```

The managed component `espressif/esp32-camera` is fetched during the build.

## Expected serial output

```text
I (xxx) camera: initializing camera (XCLK=15 MHz, QVGA JPEG)
I (xxx) camera: sensor: OV2640 PID=0x26 VER=...
I (xxx) camera: frame 0: 320x240 len=... bytes fmt=...
...
I (xxx) camera: camera bring-up OK
```
