import json

from esp32_agent.cli import main


VALID_SPEC = {
    "target": "esp32s3",
    "framework": "arduino",
    "pins": [
        {
            "gpio": 8,
            "function": "I2C_SDA",
            "protocol_bus": "i2c",
            "device": "SSD1306",
            "direction": "inout",
            "pull": "external_up",
        },
        {
            "gpio": 9,
            "function": "I2C_SCL",
            "protocol_bus": "i2c",
            "device": "SSD1306",
            "direction": "output",
            "pull": "external_up",
        },
    ],
}


def test_chips(capsys):
    assert main(["chips"]) == 0
    assert "esp32s3" in capsys.readouterr().out


def test_chip_json(capsys):
    assert main(["chip", "esp32s3", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["target"] == "esp32s3"


def test_validate_valid(tmp_path, capsys):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(VALID_SPEC), encoding="utf-8")
    assert main(["validate", str(spec)]) == 0
    assert "VALID" in capsys.readouterr().out


def test_validate_invalid(tmp_path, capsys):
    bad = dict(VALID_SPEC)
    bad["pins"] = [{"gpio": 27, "function": "GPIO_OUT", "direction": "output"}]
    spec = tmp_path / "bad.json"
    spec.write_text(json.dumps(bad), encoding="utf-8")
    assert main(["validate", str(spec)]) == 1
    assert "INVALID" in capsys.readouterr().out


def test_generate(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(VALID_SPEC), encoding="utf-8")
    out = tmp_path / "out"
    assert main(["generate", str(spec), "-o", str(out)]) == 0
    assert (out / "src" / "main.cpp").exists()
    assert (out / "platformio.ini").exists()


def test_generate_unknown_protocol_rejected(tmp_path, capsys):
    spec = {
        "target": "esp32s3",
        "framework": "arduino",
        "pins": [{"gpio": 48, "function": "X", "protocol_bus": "ws9999", "direction": "output"}],
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    out = tmp_path / "out"
    assert main(["generate", str(path), "-o", str(out)]) == 1
    assert "ws9999" in capsys.readouterr().err
    assert not (out / "src" / "main.cpp").exists()


def test_generate_allow_unsupported_scaffold(tmp_path):
    spec = {
        "target": "esp32s3",
        "framework": "arduino",
        "pins": [{"gpio": 48, "function": "X", "protocol_bus": "ws9999", "direction": "output"}],
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    out = tmp_path / "out"
    assert main(["generate", str(path), "-o", str(out), "--allow-unsupported"]) == 0
    main_cpp = (out / "src" / "main.cpp").read_text(encoding="utf-8")
    assert "TODO: unsupported" in main_cpp


def test_generate_espidf_override(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(VALID_SPEC), encoding="utf-8")
    out = tmp_path / "idf"
    assert main(["generate", str(spec), "-o", str(out), "--framework", "espidf"]) == 0
    assert (out / "main" / "main.c").exists()
    assert (out / "CMakeLists.txt").exists()


def test_knowledge_local_search(capsys):
    assert main(["knowledge", "search", "field failure", "--source", "local", "--top", "3", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list)
    assert data


def test_explain_knowledge_doc(capsys):
    assert main(["explain", "field-failure-casebook", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["type"] == "casebook"


def test_device_info_missing_port(capsys):
    assert main(["device", "info", "--port", "COM_NOPE", "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["present"] is False


def test_device_detect(capsys):
    assert main(["device", "detect", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list)


def test_flash_requires_yes(tmp_path, capsys):
    (tmp_path / "platformio.ini").write_text("[env:esp32s3]\n", encoding="utf-8")
    assert main(["flash", str(tmp_path), "--port", "COM7"]) == 2
    assert "requires --yes" in capsys.readouterr().err


def test_skills_list_and_search(capsys):
    assert main(["skills", "list", "--limit", "3"]) == 0
    assert capsys.readouterr().out
    assert main(["skills", "search", "flash", "--limit", "3", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list)


def test_explain_hint_and_skill(capsys):
    assert main(["explain", "FLASH_NO_PRESENT_PORT"]) == 0
    assert "FLASH_NO_PRESENT_PORT" in capsys.readouterr().out
    assert main(["explain", "esp32-build-fix", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["id"] == "esp32-build-fix"


def test_troubleshoot_text(capsys):
    assert main(["troubleshoot", "--text", "Failed to connect: No serial data received", "--stage", "flash"]) == 0
    assert "FLASH_FAILED_CONNECT" in capsys.readouterr().out


def test_doctor_json(capsys):
    main(["doctor", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert "checks" in data


def test_doctor_build_json(capsys):
    main(["doctor", "--build", "--json"])
    data = json.loads(capsys.readouterr().out)
    codes = [check["code"] for check in data["checks"]]
    assert "BUILD_ENV_PYTHON" in codes
    assert "BUILD_ENV_TARGET" in codes


def test_tools(capsys):
    assert main(["tools"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "espidf" in data
