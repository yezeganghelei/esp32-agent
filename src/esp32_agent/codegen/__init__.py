"""Code generation for Arduino and ESP-IDF."""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, List

from ..models import Chip, ProjectSpec
from . import arduino, common, espidf
from .capabilities import (
    UnsupportedCapabilityError,
    find_unsupported,
    supported_capabilities,
)
from .fragment import GeneratedProject, GenerationContext
from .generators import collect_devices, generator_for

__all__ = [
    "generate_project",
    "generate_project_result",
    "UnsupportedCapabilityError",
    "GeneratedProject",
    "supported_capabilities",
]


def _strip_unsupported(spec: ProjectSpec) -> ProjectSpec:
    supported = set(supported_capabilities())
    pins = [
        pin
        for pin in spec.pins
        if not pin.protocol_bus or pin.protocol_bus.lower() in supported
    ]
    devices = [
        device for device in spec.devices if device.kind.lower() in supported
    ]
    return replace(spec, pins=pins, devices=devices)


def _metadata(spec: ProjectSpec, chip: Chip):
    symbols = common.pin_symbols(spec.pins)
    references: List[str] = []
    warnings: List[str] = []
    dependencies = {"arduino": [], "espidf": []}
    for device in spec.devices:
        generator = generator_for(device)
        if generator is None:
            continue
        references.extend(generator.references())
        context = GenerationContext(spec, chip, device, symbols)
        if spec.framework == "espidf":
            fragment = generator.espidf(context)
            dependencies["espidf"].extend(fragment.idf_components)
        else:
            fragment = generator.arduino(context)
            dependencies["arduino"].extend(fragment.platformio_libs)
        warnings.extend(fragment.warnings)
        references.extend(fragment.references)
    return references, warnings, dependencies


def generate_project_result(
    spec: ProjectSpec,
    chip: Chip,
    allow_unsupported: bool = False,
) -> GeneratedProject:
    unsupported = find_unsupported(spec)
    if unsupported and not allow_unsupported:
        raise UnsupportedCapabilityError(unsupported, supported_capabilities())

    warnings: List[str] = []
    effective = spec
    if unsupported:
        warnings.extend(
            f"unsupported capability: {item}; scaffold generated, driver not implemented"
            for item in unsupported
        )
        effective = _strip_unsupported(spec)

    effective = replace(effective, devices=collect_devices(effective))

    if effective.framework == "espidf":
        files = espidf.generate(effective, chip)
    else:
        files = arduino.generate(effective, chip)

    if unsupported:
        key = "main/main.c" if effective.framework == "espidf" else "src/main.cpp"
        todo = ["// TODO: unsupported capabilities:"]
        todo.extend(f"// - {item}" for item in unsupported)
        todo.append("")
        if key in files:
            files[key] = "\n".join(todo) + files[key]

    references, generator_warnings, dependencies = _metadata(effective, chip)
    warnings.extend(generator_warnings)
    return GeneratedProject(
        files=files,
        warnings=warnings,
        references=sorted(set(references)),
        dependencies=dependencies,
    )


def generate_project(spec: ProjectSpec, chip: Chip) -> Dict[str, str]:
    """Backwards-compatible wrapper returning only generated files."""
    return generate_project_result(spec, chip).files
