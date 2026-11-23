"""MicroPython BLE GATT peripheral (ESP32-S3).

Device: ESP32-S3-BLE
Service: 0xFFE0, characteristic 0xFFE1 (read/write/notify)
Value: "Hello from ESP32-S3"
"""

import bluetooth
import struct
import time

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3

_FLAG_READ = bluetooth.FLAG_READ
_FLAG_WRITE = bluetooth.FLAG_WRITE
_FLAG_NOTIFY = bluetooth.FLAG_NOTIFY

_NAME = b"ESP32-S3-BLE"
_SERVICE = bluetooth.UUID(0xFFE0)
_CHAR = (
    bluetooth.UUID(0xFFE1),
    _FLAG_READ | _FLAG_WRITE | _FLAG_NOTIFY,
)
_SERVICE_DEF = (_SERVICE, (_CHAR,))

ble = bluetooth.BLE()
ble.active(True)
try:
    ble.config(gap_name="ESP32-S3-BLE")
except Exception:
    pass

((char_handle,),) = ble.gatts_register_services((_SERVICE_DEF,))
ble.gatts_write(char_handle, b"Hello from ESP32-S3")


def _advertise():
    payload = bytearray()
    payload += struct.pack("BBB", 2, 0x01, 0x06)  # flags: LE general discoverable
    payload += struct.pack("BBH", 3, 0x03, 0xFFE0)  # complete 16-bit service UUID
    payload += struct.pack("BB", len(_NAME) + 1, 0x09) + _NAME
    ble.gap_advertise(100_000, adv_data=payload, connectable=True)


def _irq(event, data):
    if event == _IRQ_CENTRAL_CONNECT:
        print("phone connected")
    elif event == _IRQ_CENTRAL_DISCONNECT:
        print("phone disconnected; advertising again")
        _advertise()
    elif event == _IRQ_GATTS_WRITE:
        _conn, attr = data
        value = ble.gatts_read(attr)
        print("phone wrote:", value)
        ble.gatts_write(attr, b"Hello from ESP32-S3")


ble.irq(_irq)

mac = ble.config("mac")[1]
print("starting BLE GATT; service=0xFFE0 char=0xFFE1")
print("BLE address", ":".join("%02X" % b for b in mac))
print('advertising as "ESP32-S3-BLE"')
_advertise()

while True:
    time.sleep(1)
