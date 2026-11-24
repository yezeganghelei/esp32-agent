# YD-ESP32-S3-COREBOARD V1.4

Board profile + schematic for the **YD-ESP32-S3-COREBOARD V1.4**
(ESP32-S3-WROOM-1). `esp32-agent` uses it to judge whether a pin assignment
fits the real board wiring.

## Folder convention

Each board lives in its own folder under `facts/boards/<board-id>/`:

```text
facts/boards/<board-id>/
  board.json        # machine-readable profile (reserved pins, onboard parts, headers)
  README.md         # human notes / extracted pinout
  *.pdf             # schematic / mechanical drawings
  *.jpg / *.png     # pinout images
```

`esp32-agent` loads `<board-id>/board.json`; the older single-file
`facts/boards/<id>.json` profiles still work. New boards should use the folder
form (`board.json` + README + PDFs in one folder).

## Usage

In a project spec:

```json
{ "target": "esp32s3", "board": "yd-esp32s3-coreboard-v1.4", "pins": [ ... ] }
```

Then `esp32-agent validate <spec>` / `esp32-agent generate <spec> ...` warns when
a board-reserved pin is used for an incompatible function, and stays silent when
it matches the on-board role (for example WS2812 on GPIO48, UART0 on GPIO43/44).

## Extracted pinout (from ESP32-S3-SCH-V1.4.pdf + ESP32-S3-Pinout.jpg)

| Signal | GPIO | Notes |
|--------|------|-------|
| On-board WS2812 data | 48 | U1 `XL-5050RGBC-WS2812B`, via 0Ω |
| BOOT button / strapping | 0 | download button, active-low |
| Native USB D- / D+ | 19 / 20 | USB-C port silkscreened `USB` (USB-JTAG/OTG) |
| UART0 TX / RX | 43 / 44 | CH343P USB-C port silkscreened `COM` (also TX/RX LEDs) |
| Reset | EN | RST button + 10k pull-up (R8) |
| Power | — | 5V → CJ6107A33 → 3.3V |

Headers (22 pins each, confirmed by the pinout image):

- **J1**: 3V3, 3V3, EN, GPIO4-8, GPIO15-18, GPIO3, GPIO46, GPIO9-14, 5V0, GND
- **J2**: GND, U0TXD, U0RXD, GPIO0/1/2, GPIO35-42, GPIO45, GPIO47, GPIO48,
  GPIO19/20, GPIO21, GND, GND

`board.json` also contains `pin_functions` for the exposed GPIOs (ADC/touch/FSPI/
JTAG/RTC/USB/strapping). GPIO3/45/46 are strapping pins and are listed under
`reserved`.

> The image supersedes the earlier schematic-only header text where they differ:
> J1.2 is **3V3** (not GND), J1.21=5V0, J1.22=GND, J2.1/21/22=GND.
