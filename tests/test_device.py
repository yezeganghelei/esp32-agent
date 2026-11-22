import importlib

from esp32_agent.device import flash, list_ports, plan_flash

flash_mod = importlib.import_module("esp32_agent.device.flash")


def test_parse_chip_formats():
    from esp32_agent.device.ports import _parse_chip

    assert _parse_chip("Chip is ESP32-S3 (QFN56)") == "ESP32-S3"
    assert _parse_chip("Chip type:          ESP32-S3 (QFN56) (revision v0.1)") == "ESP32-S3"


def test_list_ports_is_list():
    assert isinstance(list_ports(), list)


def test_flash_requires_yes(tmp_path):
    (tmp_path / "platformio.ini").write_text("[env:esp32s3]\n", encoding="utf-8")
    result = flash(str(tmp_path), framework="arduino", port="COM1", yes=False)
    assert not result.ok
    assert "yes" in (result.error or "").lower()


def test_plan_flash_arduino(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text("[env:esp32s3]\n", encoding="utf-8")
    monkeypatch.setattr(
        flash_mod.shutil, "which", lambda name: "/usr/bin/pio" if name == "pio" else None
    )
    command = plan_flash(str(tmp_path), "arduino", "COM7")
    assert "upload" in command
    assert "COM7" in command


def test_plan_flash_espidf(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    monkeypatch.setattr(
        flash_mod.shutil,
        "which",
        lambda name: "/usr/bin/idf.py" if name == "idf.py" else None,
    )
    command = plan_flash(str(tmp_path), "espidf", "COM7")
    assert "flash" in command


def test_dry_run(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text("[env:esp32s3]\n", encoding="utf-8")
    monkeypatch.setattr(
        flash_mod.shutil, "which", lambda name: "/usr/bin/pio" if name == "pio" else None
    )
    result = flash(str(tmp_path), framework="arduino", port="COM7", dry_run=True)
    assert result.ok
    assert result.dry_run
    assert "upload" in result.command


def test_esptool_fallback_uses_build_cwd(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    build = tmp_path / "build"
    build.mkdir()
    (build / "flash_args").write_text("--flash_mode dio\n0x0 bootloader.bin\n", encoding="utf-8")
    monkeypatch.setattr(flash_mod.shutil, "which", lambda name: None)
    monkeypatch.setattr(flash_mod, "esptool_command", lambda: ["esptool"])

    command = plan_flash(str(tmp_path), "espidf", "COM7")
    assert command[-1] == "@flash_args"
    result = flash(str(tmp_path), framework="espidf", port="COM7", dry_run=True)
    assert result.ok
    assert result.cwd == str(build)


def test_missing_project(tmp_path):
    result = flash(str(tmp_path / "nope"), framework="arduino", port="COM7", yes=True)
    assert not result.ok
    assert "does not exist" in (result.error or "")
