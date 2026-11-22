# wifi-softap

ESP32-S3 **Wi-Fi SoftAP** example: the chip creates a 2.4 GHz hotspot that a
phone can join. It hands out DHCP leases (`192.168.4.x`) and serves a small web
page at `http://192.168.4.1`.

> Naming: a **Wi-Fi station (STA)** joins an existing router. To let a *phone
> connect to the ESP32*, the ESP32 must run in **SoftAP** mode (this example).
> If you actually want STA mode, change `WIFI_MODE_AP` to `WIFI_MODE_STA` and
> fill in the router credentials.

## Phone test

1. On the phone, open Wi-Fi settings.
2. Connect to SSID **`ESP32-S3-AP`**, password **`12345678`**.
3. The phone gets an address like `192.168.4.2`.
4. Open a browser at **`http://192.168.4.1`** — the ESP32 page should load.

## Serial output

```
I (xxx) wifi_softap: SoftAP started: SSID="ESP32-S3-AP" password="12345678" channel=6
I (xxx) wifi_softap: SoftAP IP: 192.168.4.1
I (xxx) wifi_softap: HTTP server listening on http://192.168.4.1/
I (xxx) wifi_softap: client connected: xx:xx:xx:xx:xx:xx
I (xxx) wifi_softap: connected clients: 1
I (xxx) wifi_softap: client disconnected: xx:xx:xx:xx:xx:xx
```

## Build

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent

# pin check (no pins used)
esp32-agent validate examples\esp-idf\wifi-softap\project.json

# build with Docker ESP-IDF 5.3
docker run --rm -v "${PWD}\examples\esp-idf\wifi-softap:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

## Flash

```powershell
esp32-agent flash examples\esp-idf\wifi-softap --framework espidf --port COM4 --yes
esp32-agent monitor --port COM4 --framework espidf --path examples\esp-idf\wifi-softap
```

## Notes

- SSID / password / channel / max clients are defined at the top of
  `main/main.c`.
- WPA2 requires a password of at least 8 characters.
- SoftAP defaults to `192.168.4.1/24`; the DHCP server is started automatically.
- 2.4 GHz only (ESP32-S3 has no 5 GHz radio).
- iOS may warn that the network has no internet — expected, since the hotspot is
  local-only. Choose "Keep trying Wi-Fi" / stay connected.
- If clients cannot get an IP, power-cycle the board and re-check the serial log
  for `SoftAP IP`.
