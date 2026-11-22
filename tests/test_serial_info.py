import importlib

from esp32_agent.device import SerialHealth, parse_boot_mode, serial_health

info_mod = importlib.import_module("esp32_agent.device.info")


def test_parse_boot_mode_download():
    result = parse_boot_mode("boot:0x0 (DOWNLOAD(USB/UART0))")
    assert result["boot"] == "0x0"
    assert result["mode"] == "DOWNLOAD(USB/UART0)"
    assert result["download"] is True


def test_parse_boot_mode_application():
    result = parse_boot_mode("boot:0x8 (SPI_FAST_FLASH_BOOT)")
    assert result["mode"] == "SPI_FAST_FLASH_BOOT"
    assert result["download"] is False


def test_parse_boot_mode_waiting():
    result = parse_boot_mode("waiting for download")
    assert result["download"] is True


def test_serial_health_state():
    health = SerialHealth(
        port="COM4",
        present=True,
        boot=parse_boot_mode("boot:0x0 (DOWNLOAD(USB/UART0))"),
    )
    assert health.state == "download"
    assert health.vid_pid == ""


def test_serial_from_hwid():
    assert (
        info_mod._serial_from_hwid(
            "USB VID:PID=303A:1001 SER=68:B6:B3:20:B4:90 LOCATION=1-1:x.0"
        )
        == "68:B6:B3:20:B4:90"
    )


def test_serial_health_missing_port(monkeypatch):
    monkeypatch.setattr(info_mod, "resolve_port", lambda port: "COM9")
    monkeypatch.setattr(info_mod, "find_port", lambda port: None)
    health = serial_health("COM9", probe=False, read_boot=False)
    assert health.present is False
    assert "not found" in (health.error or "")
