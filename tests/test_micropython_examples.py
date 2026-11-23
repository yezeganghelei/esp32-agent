import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_micropython_app_examples():
    for name in ("ble-gatt", "wifi-softap"):
        folder = EXAMPLES / "micropython" / name
        assert (folder / "main.py").is_file(), name
        assert (folder / "README.md").is_file(), name
        spec = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        assert spec["framework"] == "micropython"
        assert spec["target"] == "esp32s3"
