"""Base class for device code generators."""

from __future__ import annotations

from typing import List, Tuple

from ..fragment import CodeFragment, GenerationContext
from ..kinds import normalize_kind
from ...models import DeviceSpec


class DeviceGenerator:
    kind: str = ""
    aliases: Tuple[str, ...] = ()

    def matches(self, device: DeviceSpec) -> bool:
        wanted = normalize_kind(device.kind)
        return wanted == self.kind or wanted in self.aliases

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        raise NotImplementedError

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        raise NotImplementedError

    def micropython(self, ctx: GenerationContext) -> CodeFragment:
        from ..micropython_devices import build_fragment

        return build_fragment(self.kind, ctx)

    def esphome(self, ctx: GenerationContext):
        from ..esphome_fragment import EsphomeFragment

        raise NotImplementedError(f"ESPHome device not implemented: {self.kind}")

    def references(self) -> List[str]:
        return []
