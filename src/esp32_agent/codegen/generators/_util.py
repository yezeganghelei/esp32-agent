"""Small helpers for device generators."""

from __future__ import annotations

from ..fragment import CodeFragment, GenerationContext
from ...models import DeviceSpec


def require_pin(device: DeviceSpec, *names: str) -> int:
    for name in names:
        if name in device.pins:
            return int(device.pins[name])
    raise ValueError(f"{device.kind} requires pins.{names[0]}")


def add_symbol(
    ctx: GenerationContext,
    frag: CodeFragment,
    role: str,
    gpio: int,
    prefix: str,
) -> str:
    name, define = ctx.symbol(role, gpio, prefix)
    if define:
        frag.defines.append(define)
    return name


def format_address(device: DeviceSpec, default: int = 0x3C) -> str:
    value = device.params.get("address", default)
    if isinstance(value, int):
        return f"0x{value:02X}"
    return str(value)
