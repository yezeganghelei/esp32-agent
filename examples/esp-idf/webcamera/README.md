# webcamera

ESP32-S3 webcam: **OV2640 + SoftAP + MJPEG HTTP stream** on
`esp32s3-camera-coreboard-v1.0` (ESP32-S3-WROOM-1-N16R8).

The board creates its own hotspot; a phone connects and opens the camera page.

## Phone test

1. Join Wi-Fi **`ESP32-S3-CAM`**, password **`12345678`**.
2. Open **`http://192.168.4.1/`** → live MJPEG stream (`/stream`).
3. `http://192.168.4.1/capture` → single JPEG.

> iOS may warn "no internet" — choose keep/stay connected; the hotspot is local.

## Build / flash / monitor

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\esp-idf\webcamera\project.json
docker run --rm -v "${PWD}\examples\esp-idf\webcamera:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\webcamera --framework espidf --port COM6 --yes
esp32-agent monitor --port COM6 --framework espidf --path examples\esp-idf\webcamera --reset
```

## Expected serial output

```text
I (xxx) webcam: camera PID=0x26 VER=0x42
I (xxx) webcam: SoftAP "ESP32-S3-CAM" password "12345678" channel 6
I (xxx) webcam: SoftAP IP: 192.168.4.1
I (xxx) webcam: HTTP server: http://192.168.4.1/  (stream: /stream)
I (xxx) webcam: webcam running; join "ESP32-S3-CAM" then open http://192.168.4.1/
```

## Notes

- Frame size VGA, JPEG quality 12, two PSRAM frame buffers.
- Camera pins come from the board profile (DVP, ESP32-S3-EYE compatible).
- If the camera is not detected, see `esp32-agent skills show esp32-camera-sccb-probe-failure --full`.
- Streaming is MJPEG (multipart JPEG), not RTSP/RTMP.
