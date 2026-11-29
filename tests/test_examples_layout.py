import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_every_idf_example_has_arduino_counterpart():
    idf_names = sorted(p.name for p in (EXAMPLES / "esp-idf").iterdir() if p.is_dir())
    arduino_names = sorted(p.name for p in (EXAMPLES / "arduino").iterdir() if p.is_dir())
    idf_only = {"lvgl-oled", "lvgl-weather"}
    assert set(idf_names) <= set(arduino_names) | idf_only

    for name in idf_names:
        if name in idf_only:
            continue
        folder = EXAMPLES / "arduino" / name
        assert (folder / f"{name}.ino").is_file(), name
        assert (folder / "README.md").is_file(), name
        spec = json.loads((folder / "project.json").read_text(encoding="utf-8"))
        assert spec["framework"] == "arduino"
        assert spec["target"] == "esp32s3"

