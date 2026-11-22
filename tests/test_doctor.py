import esp32_agent.diagnose.environment as env


def test_doctor_returns_checks(monkeypatch):
    monkeypatch.setattr(env, "ghost_ports", lambda: [])
    result = env.run_doctor()
    assert "checks" in result
    assert "hint_codes" in result
    assert isinstance(result["checks"], list)


def test_no_port_hint(monkeypatch):
    monkeypatch.setattr(env, "list_ports", lambda: [])
    monkeypatch.setattr(env, "ghost_ports", lambda: [])
    result = env.run_doctor()
    assert "FLASH_NO_PRESENT_PORT" in result["hint_codes"]


def test_ghost_ports_is_list():
    assert isinstance(env.ghost_ports(), list)


def test_serial_checks_download_mode(monkeypatch):
    class FakeHealth:
        present = True
        openable = True
        port = "COM4"
        vid_pid = "303A:1001"
        serial_number = "68:B6:B3:20:B4:90"
        boot = {"boot": "0x0", "mode": "DOWNLOAD(USB/UART0)", "download": True}
        recent_lines = ["waiting for download"]

    monkeypatch.setattr(env, "serial_health", lambda *args, **kwargs: FakeHealth())
    checks = {check.code: check for check in env._serial_checks("COM4")}
    assert checks["SERIAL_PORT"].status == "ok"
    assert checks["SERIAL_BOOT_MODE"].status == "warning"
    assert "BOOT_DOWNLOAD_MODE" in checks["SERIAL_BOOT_MODE"].hint_codes


def test_ghost_port_hint(monkeypatch):
    monkeypatch.setattr(env, "list_ports", lambda: [])
    monkeypatch.setattr(
        env,
        "ghost_ports",
        lambda: [{"name": "COM3", "status": "Unknown", "present": False}],
    )
    result = env.run_doctor()
    assert "PORT_NOT_ENUMERATED" in result["hint_codes"]
