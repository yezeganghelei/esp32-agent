import importlib

from esp32_agent.build import compile_project, detect_tools, plan_build

runner = importlib.import_module("esp32_agent.build.runner")


class FakeCompleted:
    returncode = 0
    stdout = "ok"
    stderr = ""


def test_plan_host_idf(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    monkeypatch.setattr(
        runner.shutil, "which", lambda name: "/usr/bin/idf.py" if name == "idf.py" else None
    )
    command = plan_build(str(tmp_path), "espidf")
    assert command[0] == "/usr/bin/idf.py"
    assert "build" in command


def test_plan_docker_espidf(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    monkeypatch.setattr(
        runner.shutil, "which", lambda name: "/usr/bin/docker" if name == "docker" else None
    )
    command = plan_build(str(tmp_path), "espidf", target="esp32s3", docker=True)
    assert command[0] == "/usr/bin/docker"
    assert "/project" in command
    assert "espressif/idf:release-v5.3" in command
    assert "set-target" in command
    assert "esp32s3" in command


def test_docker_missing(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    monkeypatch.setattr(runner.shutil, "which", lambda name: None)
    result = compile_project(str(tmp_path), "espidf", docker=True)
    assert not result.ok
    assert "docker not found" in (result.error or "")


def test_docker_arduino_rejected(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text("[env:x]\n", encoding="utf-8")
    monkeypatch.setattr(
        runner.shutil, "which", lambda name: "/usr/bin/docker" if name == "docker" else None
    )
    result = compile_project(str(tmp_path), "arduino", docker=True)
    assert not result.ok
    assert "ESP-IDF only" in (result.error or "")


def test_compile_docker_runs(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    (tmp_path / "sdkconfig").write_text('CONFIG_IDF_TARGET="esp32s3"\n', encoding="utf-8")
    monkeypatch.setattr(
        runner.shutil, "which", lambda name: "/usr/bin/docker" if name == "docker" else None
    )
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        return FakeCompleted()

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    result = compile_project(str(tmp_path), "espidf", docker=True)
    assert result.ok
    assert result.docker
    assert "idf.py" in result.command
    assert captured["command"][0] == "/usr/bin/docker"


def test_detect_tools_includes_docker(monkeypatch):
    monkeypatch.setattr(
        runner.shutil,
        "which",
        lambda name: f"/usr/bin/{name}" if name in ("docker", "idf.py") else None,
    )
    tools = detect_tools()
    assert tools["docker"] == "/usr/bin/docker"
    assert tools["espidf"] == "/usr/bin/idf.py"
