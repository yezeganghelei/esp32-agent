# wifi-softap (MicroPython)

MicroPython Wi-Fi SoftAP + minimal HTTP server for ESP32-S3.

- SSID: `ESP32-S3-AP`
- Password: `12345678`
- Channel: 6
- URL: `http://192.168.4.1/`

## Run

```powershell
python -m mpremote connect COM5 fs cp examples\micropython\wifi-softap\main.py :main.py
python -m mpremote connect COM5 reset
```

Join `ESP32-S3-AP` and open `http://192.168.4.1/`.

## Verified (2026-11-22, COM5)

- Serial: `SoftAP started`, `SoftAP IP: 192.168.4.1`,
  `HTTP server listening on http://192.168.4.1/`.
- Host joined the AP (client IP `192.168.4.2`) and `GET /` returned
  `HTTP 200` with the page; host Wi-Fi was restored afterwards.
