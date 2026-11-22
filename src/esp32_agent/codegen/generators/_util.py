"""Small helpers for device generators."""

from __future__ import annotations

from typing import List, Optional

from ..fragment import CodeFragment, GenerationContext
from ...facts.loader import load_board
from ...models import DeviceSpec


def require_pin(device: DeviceSpec, *names: str) -> int:
    for name in names:
        if name in device.pins:
            return int(device.pins[name])
    raise ValueError(f"{device.kind} requires pins.{names[0]}")


def resolve_pin(
    ctx: GenerationContext,
    device: DeviceSpec,
    role: str,
    board_section: str,
    board_keys: Optional[List[str]] = None,
    required: bool = True,
) -> Optional[int]:
    """Pin from ``device.pins`` first, else from ``board.onboard.<section>``."""
    if role in device.pins:
        return int(device.pins[role])
    board = load_board(ctx.spec.board) if ctx.spec.board else None
    section = ((board or {}).get("onboard") or {}).get(board_section) or {}
    keys = board_keys or [role]
    for key in keys:
        if section.get(key) is not None:
            return int(section[key])
    if required:
        raise ValueError(
            f"{device.kind} requires pins.{role} "
            f"(or board onboard.{board_section}.{keys[0]})"
        )
    return None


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
