# Board profiles

One folder per board: `facts/boards/<board-id>/` containing:

```text
facts/boards/<board-id>/
  board.json        # machine-readable profile (reserved pins, onboard parts, headers)
  README.md         # human notes / extracted pinout
  *.pdf             # schematic / mechanical drawings
```

`esp32-agent` loads `<board-id>/board.json`; the older single-file
`facts/boards/<id>.json` profiles still work.

## Create a new board

1. Create `facts/boards/<board-id>/` and put the schematic PDF(s) inside.
2. Install the optional PDF dependencies once:

   ```bash
   pip install -e .[pdf,ocr]   # pypdf + pypdfium2 + rapidocr
   ```

3. Generate the profile:

   ```bash
   python scripts/generate_board_profile.py src/esp32_agent/facts/boards/<board-id>
   ```

   The script extracts the board name, chip target, on-board functions
   (RGB/WS2812, BOOT, USB, UART0), header pin map and, when the module part
   number is present, flash/PSRAM size. Pass overrides for anything not in the
   PDF text layer:

   ```bash
   python scripts/generate_board_profile.py <folder> \
     --module ESP32-S3-WROOM-1-N16R8 --flash-mb 16 --psram-mb 8
   ```

   Image-based pinout PDFs (no text layer) are rendered and OCR'd automatically.
   The recognized `pin_functions` (e.g. `CAM_*`, `SD_*`, `WS2812`, `LED`,
   ADC/TOUCH/JTAG) are recorded and used to fill `onboard` / `reserved`. Use
   `--ocr` to force OCR on every PDF.

4. Review `board.json` against the schematic — extraction is heuristic, and
   unlisted pins are left out rather than guessed.
5. Reference it from a project spec with `"board": "<board-id>"`.

Useful flags: `--pdf <file>`, `--target esp32s3`, `--name`, `--module`,
`--flash-mb`, `--psram-mb`, `--psram-mode oct|quad`, `--ocr`, `--force`, `--json`.
