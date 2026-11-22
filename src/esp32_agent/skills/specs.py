"""Map chip targets to vendored per-chip specification references."""

from __future__ import annotations

from pathlib import Path

from ..models import normalize_target

_CORPUS_REFERENCES = (
    Path(__file__).resolve().parent
    / "corpus"
    / "esp32-ai-agent-skill"
    / "references"
)


def variant_of(target: str) -> str:
    """Return the corpus folder name for a target (``esp32s3`` -> ``esp32-s3``)."""
    key = normalize_target(target)
    if key == "esp32" or not key.startswith("esp32"):
        return key
    return "esp32-" + key[len("esp32") :]


def spec_skill_id(target: str) -> str:
    """Registry id for the chip spec, e.g. ``ref:esp32-s3/specs``."""
    return f"ref:{variant_of(target)}/specs"


def spec_reference_path(target: str) -> str:
    """Package-relative path used in generated project references."""
    return (
        "skills/corpus/esp32-ai-agent-skill/references/"
        f"{variant_of(target)}/specs.md"
    )


def spec_file(target: str) -> Path:
    """Absolute path to the vendored ``specs.md``."""
    return _CORPUS_REFERENCES / variant_of(target) / "specs.md"


def has_spec(target: str) -> bool:
    """Whether a vendored spec exists for the target."""
    try:
        return spec_file(target).is_file()
    except OSError:
        return False
