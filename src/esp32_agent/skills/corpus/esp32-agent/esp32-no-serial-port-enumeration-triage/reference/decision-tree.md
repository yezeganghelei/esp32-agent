# No serial port: decision tree

```
No COM port in `esp32-agent device detect`
│
├─ Power LED off
│   └─ cable / host port / board power → replace cable, direct port
│
├─ LED on, no USB connect sound, no new PnP device
│   └─ charge-only cable / dock / wrong connector
│       ├─ use a known data cable
│       ├─ connect directly to the host
│       └─ try the other connector (UART vs USB)
│
├─ New PnP device, unknown / yellow mark
│   ├─ VID_10C4  → CP210x driver
│   ├─ VID_1A86  → CH340 driver
│   ├─ VID_0403  → FTDI driver
│   └─ VID_303A  → native USB-Serial/JTAG (usbser, Win10/11)
│
├─ Only Present=False records (COM3/COM4)
│   ├─ remove hidden devices in Device Manager
│   └─ replug, re-run `device detect`
│
└─ Port appears, but flashing fails
    ├─ "could not open port" → wrong COM / port busy
    ├─ "Failed to connect"   → BOOT+RESET / cable / lower baud
    ├─ "Wrong boot mode"     → manual download mode
    └─ "invalid header"      → offsets / flash size / partial write
```

## Connector choice

```
Board has two USB connectors
├─ UART / COM  → USB-to-UART bridge (CP210x/CH340): most reliable first flash
└─ USB         → native USB-Serial/JTAG: no driver, re-enumerates on reset
                 use BOOT+RESET if the port disappears
```

## First flash verification

```
probe (flash_id)
  ├─ chip type / MAC / flash size
  └─ Embedded PSRAM?
       ├─ yes → CONFIG_SPIRAM + OCT + 80MHz, rebuild
       └─ no  → leave disabled

flash
  └─ @flash_args must run from build/ (agent handles this)

monitor
  └─ boot log reaches app_main
```
