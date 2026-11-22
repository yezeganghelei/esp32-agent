import importlib

env = importlib.import_module("esp32_agent.diagnose.environment")


def make_project(tmp_path, sdk="esp32s3", cache=None):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    (tmp_path / "sdkconfig").write_text(f'CONFIG_IDF_TARGET="{sdk}"\n', encoding="utf-8")
    if cache:
        build = tmp_path / "build"
        build.mkdir(exist_ok=True)
        (build / "CMakeCache.txt").write_text(
            f"IDF_TARGET:STRING={cache}\n", encoding="utf-8"
        )
    return tmp_path


def test_build_checks_cache_mismatch(tmp_path, monkeypatch):
    project = make_project(tmp_path, "esp32s3", "esp32s2")
    monkeypatch.setattr(env.shutil, "which", lambda name: None)
    checks = {check.code: check for check in env._build_checks(str(project), "esp32s3")}
    assert checks["BUILD_ENV_CACHE"].status == "error"
    assert "BUILD_ENV_CACHE_TARGET" in checks["BUILD_ENV_CACHE"].hint_codes


def test_build_checks_target_mismatch(tmp_path, monkeypatch):
    project = make_project(tmp_path, "esp32s3")
    monkeypatch.setattr(env.shutil, "which", lambda name: None)
    checks = {check.code: check for check in env._build_checks(str(project), "esp32c6")}
    assert checks["BUILD_ENV_TARGET"].status == "error"
    assert "BUILD_ENV_TARGET_MISMATCH" in checks["BUILD_ENV_TARGET"].hint_codes


def test_build_checks_disk_low(tmp_path, monkeypatch):
    project = make_project(tmp_path, "esp32s3")
    monkeypatch.setattr(env.shutil, "which", lambda name: None)
    usage = type("Usage", (), {"total": 1, "used": 1, "free": 1024})()
    monkeypatch.setattr(env.shutil, "disk_usage", lambda path: usage)
    checks = {check.code: check for check in env._build_checks(str(project), "esp32s3")}
    assert checks["BUILD_ENV_DISK"].status == "warning"
    assert "BUILD_ENV_DISK" in checks["BUILD_ENV_DISK"].hint_codes


def test_build_checks_path_with_space(tmp_path, monkeypatch):
    project = tmp_path / "my project"
    project.mkdir()
    (project / "sdkconfig").write_text(
        'CONFIG_IDF_TARGET="esp32s3"\n', encoding="utf-8"
    )
    monkeypatch.setattr(env.shutil, "which", lambda name: None)
    checks = {check.code: check for check in env._build_checks(str(project), "esp32s3")}
    assert checks["BUILD_ENV_PATH"].status == "warning"
    assert "BUILD_ENV_PATH" in checks["BUILD_ENV_PATH"].hint_codes


def test_build_env_pio_and_arduino(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text(
        "[env:esp32s3]\nframework = arduino\n", encoding="utf-8"
    )
    monkeypatch.setattr(
        env.shutil,
        "which",
        lambda name: {"pio": "/usr/bin/pio", "arduino-cli": "/usr/bin/arduino-cli"}.get(name),
    )

    def fake_version(command, timeout=10):
        exe = command[0].split("/")[-1]
        if exe == "pio" and command[1:] == ["--version"]:
            return 0, "PlatformIO Core, version 6.1.0"
        if exe == "pio" and command[1:] == ["platform", "list"]:
            return 0, "espressif32 @ 6.12.0"
        if exe == "arduino-cli" and command[1:] == ["version"]:
            return 0, "arduino-cli Version: 1.0.4"
        if exe == "arduino-cli" and command[1:] == ["core", "list"]:
            return 0, "esp32:esp32 3.0.0"
        return 0, "x"

    monkeypatch.setattr(env, "_run_version", fake_version)
    checks = {check.code: check for check in env._build_checks(str(tmp_path), "esp32s3")}
    assert checks["BUILD_ENV_PIO"].status == "ok"
    assert checks["BUILD_ENV_PIO_PLATFORM"].status == "ok"
    assert checks["BUILD_ENV_ARDUINO_CLI"].status == "ok"
    assert checks["BUILD_ENV_ARDUINO_CORE"].status == "ok"
    assert checks["BUILD_ENV_FRAMEWORK"].status == "ok"


def test_build_env_pio_platform_missing(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text(
        "[env:x]\nframework = arduino\n", encoding="utf-8"
    )
    monkeypatch.setattr(
        env.shutil, "which", lambda name: "/usr/bin/pio" if name == "pio" else None
    )

    def fake_version(command, timeout=10):
        if command[1:] == ["--version"]:
            return 0, "PlatformIO Core, version 6.1.0"
        if command[1:] == ["platform", "list"]:
            return 0, "No platforms installed."
        return 0, "x"

    monkeypatch.setattr(env, "_run_version", fake_version)
    checks = {check.code: check for check in env._build_checks(str(tmp_path), "esp32s3")}
    assert checks["BUILD_ENV_PIO_PLATFORM"].status == "warning"
    assert "BUILD_ENV_PIO_PLATFORM" in checks["BUILD_ENV_PIO_PLATFORM"].hint_codes


def test_build_env_arduino_core_missing(tmp_path, monkeypatch):
    (tmp_path / "platformio.ini").write_text(
        "[env:x]\nframework = arduino\n", encoding="utf-8"
    )
    monkeypatch.setattr(
        env.shutil,
        "which",
        lambda name: "/usr/bin/arduino-cli" if name == "arduino-cli" else None,
    )

    def fake_version(command, timeout=10):
        if command[1:] == ["version"]:
            return 0, "arduino-cli Version: 1.0.4"
        if command[1:] == ["core", "list"]:
            return 0, "No cores installed."
        return 0, "x"

    monkeypatch.setattr(env, "_run_version", fake_version)
    checks = {check.code: check for check in env._build_checks(str(tmp_path), "esp32s3")}
    assert checks["BUILD_ENV_ARDUINO_CORE"].status == "warning"
    assert "BUILD_ENV_ARDUINO_CORE" in checks["BUILD_ENV_ARDUINO_CORE"].hint_codes


def test_build_env_idf_toolchain(tmp_path, monkeypatch):
    (tmp_path / "CMakeLists.txt").write_text("project(x)\n", encoding="utf-8")
    (tmp_path / "sdkconfig").write_text(
        'CONFIG_IDF_TARGET="esp32s3"\n', encoding="utf-8"
    )
    mapping = {
        "idf.py": "/usr/bin/idf.py",
        "xtensa-esp32s3-elf-gcc": "/usr/bin/xtensa-esp32s3-elf-gcc",
    }
    monkeypatch.setattr(env.shutil, "which", lambda name: mapping.get(name))

    def fake_version(command, timeout=10):
        exe = command[0].split("/")[-1]
        if exe == "idf.py" and command[1:] == ["--version"]:
            return 0, "ESP-IDF v5.3.6"
        if exe == "idf.py" and command[1:] == ["--list-targets"]:
            return 0, "esp32 esp32s2 esp32s3 esp32c3"
        if exe == "xtensa-esp32s3-elf-gcc":
            return 0, "xtensa-esp32s3-elf-gcc (crosstool-NG) 12.2.0"
        return 0, "x"

    monkeypatch.setattr(env, "_run_version", fake_version)
    checks = {check.code: check for check in env._build_checks(str(tmp_path), "esp32s3")}
    assert checks["BUILD_ENV_IDF"].status == "ok"
    assert checks["BUILD_ENV_IDF_TOOLCHAIN"].status == "ok"
    assert checks["BUILD_ENV_IDF_TARGET_LIST"].status == "ok"


def test_doctor_build_includes_checks(tmp_path, monkeypatch):
    project = make_project(tmp_path, "esp32s3")
    monkeypatch.setattr(env, "list_ports", lambda: [])
    monkeypatch.setattr(env, "ghost_ports", lambda: [])
    monkeypatch.setattr(env.shutil, "which", lambda name: None)
    result = env.run_doctor(str(project), build=True, target="esp32s3")
    codes = [check["code"] for check in result["checks"]]
    assert "BUILD_ENV_TARGET" in codes
    assert "BUILD_ENV_DISK" in codes
