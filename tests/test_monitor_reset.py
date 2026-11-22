import importlib

monitor_mod = importlib.import_module("esp32_agent.device.monitor")


class FakePort:
    def __init__(self):
        object.__setattr__(self, "events", [])
        object.__setattr__(self, "dtr", None)
        object.__setattr__(self, "rts", None)

    def __setattr__(self, name, value):
        if name in ("dtr", "rts"):
            self.events.append((name, value))
        object.__setattr__(self, name, value)

    def reset_input_buffer(self):
        self.events.append(("flush",))


def test_reset_skipped_for_usb_jtag(monkeypatch, capsys):
    monkeypatch.setattr(monitor_mod, "_port_vid", lambda device: 0x303A)
    port = FakePort()
    monitor_mod._reset_to_run(port, "COM4")
    assert port.events == []
    assert "skipped" in capsys.readouterr().err


def test_reset_pulse_for_uart_bridge(monkeypatch):
    monkeypatch.setattr(monitor_mod, "_port_vid", lambda device: 0x1A86)
    port = FakePort()
    monitor_mod._reset_to_run(port, "COM6")
    assert ("dtr", False) in port.events
    assert ("rts", True) in port.events
    assert ("rts", False) in port.events
    assert ("flush",) in port.events
