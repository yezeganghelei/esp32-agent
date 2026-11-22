# partition-table

ESP32-S3 example that **lists the flash partition table at runtime** and prints
the running app partition. Uses the iterator API `esp_partition_find()` /
`esp_partition_get()` / `esp_partition_next()` from the `esp_partition`
component.

The layout is defined in `partitions.csv` (16 MB flash) and selected through
`sdkconfig.defaults` (`CONFIG_PARTITION_TABLE_CUSTOM`).

## Partition layout (`partitions.csv`)

| Name | Type | Subtype | Offset | Size | End |
|------|------|---------|--------|------|-----|
| `nvs` | data | nvs | `0x009000` | `0x006000` | `0x00F000` |
| `phy_init` | data | phy | `0x00F000` | `0x001000` | `0x010000` |
| `factory` | app | factory | `0x010000` | `0x200000` | `0x210000` |
| `storage` | data | spiffs | `0x210000` | `0x400000` | `0x610000` |

> The rest of the 16 MB (`0x610000`–`0x1000000`) is left unallocated. Edit
> `partitions.csv` to add/modify partitions; keep app offsets 64 KB aligned.

## Serial output

```text
I (xxx) partitions: ESP32-S3 flash partition table (target=esp32s3)
I (xxx) partitions: label        type  subtype    offset     size       flags
I (xxx) partitions: nvs          data  nvs        0x009000   0x006000
I (xxx) partitions: phy_init     data  phy        0x00f000   0x001000
I (xxx) partitions: factory      app   factory    0x010000   0x200000
I (xxx) partitions: storage      data  spiffs     0x210000   0x400000
I (xxx) partitions: total 4 partition(s)
I (xxx) partitions: running app: factory @ 0x010000 (size 0x200000)
I (xxx) partitions: done
```

## Build

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\esp-idf\partition-table\project.json
docker run --rm -v "${PWD}\examples\esp-idf\partition-table:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

## Flash / monitor

Use the board's **`COM`/`UART`** USB port (stable; the `USB`/USB-JTAG port is
DTR/RTS-sensitive). Adjust the port to your machine.

```powershell
esp32-agent flash examples\esp-idf\partition-table --framework espidf --port COM5 --yes
esp32-agent monitor --port COM5 --framework espidf --path examples\esp-idf\partition-table
```

## Notes

- The printed table is read from the **running** partition table, so it always
  reflects what was actually flashed.
- `encrypted` / `readonly` flags come from the partition entry.
- The bootloader also prints the same table at boot (`I (xx) boot: Partition Table:`).
