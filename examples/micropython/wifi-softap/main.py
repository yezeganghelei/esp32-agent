"""MicroPython Wi-Fi SoftAP + minimal HTTP server (ESP32-S3).

SSID: ESP32-S3-AP  password: 12345678  channel: 6
URL:  http://192.168.4.1/
"""

import network
import socket
import time

SSID = "ESP32-S3-AP"
PASS = "12345678"

ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(
    essid=SSID,
    password=PASS,
    channel=6,
    authmode=network.AUTH_WPA_WPA2_PSK,
)

mac = ap.config("mac")
print("SoftAP started: SSID=\"%s\" password=\"%s\" channel=6" % (SSID, PASS))
print("SoftAP IP:", ap.ifconfig()[0])
print("SoftAP MAC:", ":".join("%02X" % b for b in mac))

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 80))
server.listen(1)
print("HTTP server listening on http://192.168.4.1/")

PAGE = (
    b"<!doctype html><html><head><meta charset='utf-8'>"
    b"<meta name='viewport' content='width=device-width,initial-scale=1'>"
    b"<title>ESP32-S3 SoftAP</title></head><body>"
    b"<h1>ESP32-S3 SoftAP</h1>"
    b"<p>Wi-Fi: <b>ESP32-S3-AP</b> / 12345678</p>"
    b"<p>Served from MicroPython at 192.168.4.1.</p>"
    b"</body></html>"
)

while True:
    try:
        client, address = server.accept()
        client.recv(1024)
        client.send(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n"
            b"Connection: close\r\n\r\n" + PAGE
        )
        client.close()
        print("client served:", address)
    except OSError as exc:
        print("HTTP error:", exc)
    time.sleep_ms(10)
