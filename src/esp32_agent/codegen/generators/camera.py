"""DVP camera generator (ESP-IDF, espressif/esp32-camera)."""

from __future__ import annotations

from typing import Dict, List, Optional

from .base import DeviceGenerator
from ..fragment import CodeFragment, GenerationContext
from ...facts.loader import load_board
from ...models import DeviceSpec

_FRAME_SIZES = {
    "QQVGA",
    "QVGA",
    "VGA",
    "SVGA",
    "XGA",
    "SXGA",
    "UXGA",
    "HD",
    "FHD",
}
_PIXEL_FORMATS = {"JPEG", "RGB565", "YUV422", "GRAYSCALE"}


def _resolve_pins(device: DeviceSpec, board: Optional[Dict]) -> Dict[str, int]:
    provided = {str(key).lower(): int(value) for key, value in device.pins.items()}
    camera = ((board or {}).get("onboard") or {}).get("camera") or {}

    def pick(name: str, keys: List[str]) -> Optional[int]:
        if name in provided:
            return provided[name]
        for key in keys:
            if camera.get(key) is not None:
                return int(camera[key])
        return None

    resolved: Dict[str, int] = {}
    for name, keys in (
        ("xclk", ["xclk"]),
        ("siod", ["siod", "sda"]),
        ("sioc", ["sioc", "scl"]),
        ("vsync", ["vsync"]),
        ("href", ["href"]),
        ("pclk", ["pclk"]),
    ):
        value = pick(name, keys)
        if value is None:
            raise ValueError(
                f"camera pin '{name}' not found; set device.pins or board onboard.camera"
            )
        resolved[name] = value

    for index in range(8):
        name = f"d{index}"
        value = pick(name, [f"y{index + 2}", name])
        if value is None:
            raise ValueError(
                f"camera data pin '{name}' not found; set device.pins or board onboard.camera"
            )
        resolved[name] = value

    resolved["pwdn"] = provided.get("pwdn", -1)
    resolved["reset"] = provided.get("reset", -1)
    return resolved


def _config(device: DeviceSpec, board: Optional[Dict]):
    pins = _resolve_pins(device, board)
    params = device.params or {}

    frame_size = str(params.get("frame_size", "QVGA")).upper()
    if frame_size not in _FRAME_SIZES:
        raise ValueError(f"unsupported camera frame_size '{frame_size}'")
    pixel_format = str(params.get("pixel_format", "JPEG")).upper()
    if pixel_format not in _PIXEL_FORMATS:
        raise ValueError(f"unsupported camera pixel_format '{pixel_format}'")

    xclk_hz = int(params.get("xclk_hz", 20000000))
    jpeg_quality = int(params.get("jpeg_quality", 12))
    fb_count = max(1, int(params.get("fb_count", 1)))
    fb_location = str(params.get("fb_location", "PSRAM")).upper()
    fb_macro = "CAMERA_FB_IN_PSRAM" if fb_location == "PSRAM" else "CAMERA_FB_IN_DRAM"
    vflip = 1 if params.get("vflip") else 0
    hmirror = 1 if params.get("hmirror") else 0
    return (
        pins,
        frame_size,
        pixel_format,
        xclk_hz,
        jpeg_quality,
        fb_count,
        fb_macro,
        vflip,
        hmirror,
    )


def _init_function(
    pins: Dict[str, int],
    frame_size: str,
    pixel_format: str,
    xclk_hz: int,
    jpeg_quality: int,
    fb_count: int,
    fb_macro: str,
    vflip: int,
    hmirror: int,
) -> str:
    return f"""static void camera_init(void) {{
    camera_config_t config = {{
        .pin_pwdn = {pins['pwdn']},
        .pin_reset = {pins['reset']},
        .pin_xclk = {pins['xclk']},
        .pin_sccb_sda = {pins['siod']},
        .pin_sccb_scl = {pins['sioc']},
        .pin_d7 = {pins['d7']},
        .pin_d6 = {pins['d6']},
        .pin_d5 = {pins['d5']},
        .pin_d4 = {pins['d4']},
        .pin_d3 = {pins['d3']},
        .pin_d2 = {pins['d2']},
        .pin_d1 = {pins['d1']},
        .pin_d0 = {pins['d0']},
        .pin_vsync = {pins['vsync']},
        .pin_href = {pins['href']},
        .pin_pclk = {pins['pclk']},
        .xclk_freq_hz = {xclk_hz},
        .ledc_timer = LEDC_TIMER_0,
        .ledc_channel = LEDC_CHANNEL_0,
        .pixel_format = PIXFORMAT_{pixel_format},
        .frame_size = FRAMESIZE_{frame_size},
        .jpeg_quality = {jpeg_quality},
        .fb_count = {fb_count},
        .fb_location = {fb_macro},
        .grab_mode = CAMERA_GRAB_WHEN_EMPTY,
    }};
    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {{
        printf("camera_init failed: 0x%x\\n", err);
        return;
    }}
    sensor_t *sensor = esp_camera_sensor_get();
    if (sensor != NULL) {{
        printf("camera sensor PID=0x%02x VER=0x%02x\\n",
               sensor->id.PID, sensor->id.VER);
        sensor->set_vflip(sensor, {vflip});
        sensor->set_hmirror(sensor, {hmirror});
    }}
}}

static void camera_capture_test(void) {{
    for (int i = 0; i < 3; i++) {{
        camera_fb_t *fb = esp_camera_fb_get();
        if (fb == NULL) {{
            printf("camera capture %d failed\\n", i);
        }} else {{
            printf("camera frame %d: %ux%u len=%u\\n", i,
                   (unsigned)fb->width, (unsigned)fb->height, (unsigned)fb->len);
            esp_camera_fb_return(fb);
        }}
        vTaskDelay(pdMS_TO_TICKS(1000));
    }}
}}"""


class CameraGenerator(DeviceGenerator):
    kind = "camera"
    aliases = ("cam", "dvp")

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        board = load_board(ctx.spec.board) if ctx.spec.board else None
        (
            pins,
            frame,
            pixel,
            xclk,
            quality,
            fb_count,
            fb_macro,
            vflip,
            hmirror,
        ) = _config(ctx.device, board)

        frag = CodeFragment()
        frag.includes.extend(
            [
                '#include "esp_camera.h"',
                '#include "driver/ledc.h"',
                '#include "freertos/FreeRTOS.h"',
                '#include "freertos/task.h"',
            ]
        )
        frag.init_functions.append(
            _init_function(
                pins, frame, pixel, xclk, quality, fb_count, fb_macro, vflip, hmirror
            )
        )
        frag.setup.extend(["camera_init();", "camera_capture_test();"])
        frag.idf_components.append("espressif/esp32-camera: ^2.0.0")
        frag.references.extend(
            [
                "skills/corpus/esp32-agent-skills/esp32-camera-pipeline/SKILL.md",
                "skills/corpus/esp32-agent-skills/esp32-camera-sccb-probe-failure/SKILL.md",
            ]
        )
        if not (board and (board.get("onboard") or {}).get("camera")):
            frag.warnings.append(
                "camera pins came from device.pins; board has no onboard.camera profile"
            )
        return frag

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        raise ValueError(
            "camera codegen currently supports ESP-IDF only; "
            "see examples/esp-idf/camera-bringup"
        )

    def references(self) -> List[str]:
        return [
            "skills/corpus/esp32-agent-skills/esp32-camera-pipeline/SKILL.md",
            "skills/corpus/esp32-agent-skills/esp32-camera-sccb-probe-failure/SKILL.md",
        ]
