"""Command-line interface for esp32-agent."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .build import compile_project, detect_tools
from .codegen import (
    UnsupportedCapabilityError,
    generate_project_result,
    supported_capabilities,
)
from .device import DeviceError, flash as flash_device, list_ports, monitor, probe_chip, serial_health
from .diagnose import classify_log, ghost_ports, run_doctor
from .facts import list_targets, load_chip
from .hints import get_hint, match_codes, render_hints
from .knowledge import (
    RagUnavailable,
    doc_path,
    get_doc,
    normalize_rag_results,
    read_doc,
    search,
    search_auto,
    search_local,
)
from .models import Chip, ProjectSpec
from .orchestrator import plan_from_text
from .skills import (
    get_skill,
    has_spec,
    list_skills,
    read_skill,
    search_skills,
    skill_path,
    spec_skill_id,
)
from .validate import format_report, validate_pinmap


def _pins_text(values) -> str:
    values = list(values or [])
    return ", ".join(str(v) for v in values) if values else "-"


def _format_chip(chip: Chip) -> str:
    lines = [f"{chip.name} ({chip.target}) [{chip.arch}]"]
    lines.append(f"GPIOs: {_pins_text(chip.gpios)}")
    lines.append(f"Flash (never use): {_pins_text(chip.flash_spi)}")
    lines.append(f"Input-only: {_pins_text(chip.input_only)}")
    if chip.psram_pins:
        lines.append(f"PSRAM: {_pins_text(chip.psram_pins)}")
    lines.append(f"USB / JTAG pins: {_pins_text(chip.usb_jtag)}")
    lines.append(f"JTAG: {_pins_text(chip.jtag)}")
    lines.append(f"UART0 console: TX {chip.uart0_tx} / RX {chip.uart0_rx}")
    if chip.adc1:
        lines.append(
            "ADC1: " + ", ".join(f"GPIO{g}=CH{c}" for g, c in sorted(chip.adc1.items()))
        )
    if chip.adc2:
        lines.append(
            "ADC2: " + ", ".join(f"GPIO{g}=CH{c}" for g, c in sorted(chip.adc2.items()))
        )
    if chip.strapping:
        lines.append("Strapping: " + _pins_text(sorted(chip.strapping, key=int)))
    if has_spec(chip.target):
        ref = spec_skill_id(chip.target)
        lines.append(f"Spec: {ref} (esp32-agent skills show {ref} --full)")
    return "\n".join(lines)


def _load_spec(path: str) -> ProjectSpec:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    return ProjectSpec.from_dict(data)


def _emit(payload: Dict[str, Any], as_json: bool, text: str) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(text)


def _cmd_chips(args: argparse.Namespace) -> int:
    for target in list_targets():
        chip = load_chip(target)
        print(f"{target:10s} {chip.name}")
    return 0


def _cmd_chip(args: argparse.Namespace) -> int:
    try:
        chip = load_chip(args.target)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(chip.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(_format_chip(chip))
    return 0


def _cmd_plan(args: argparse.Namespace) -> int:
    plan = plan_from_text(args.text)
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    spec = plan["spec"]
    lines = [
        f"Target: {spec['target']} | Framework: {spec['framework']} | WiFi: {spec['wifi']}",
    ]
    if plan["detected"]:
        lines.append(
            "Devices: " + ", ".join(f"{d['device']} ({d['protocol']})" for d in plan["detected"])
        )
    if spec["pins"]:
        lines.append("Pins:")
        for pin in spec["pins"]:
            lines.append(
                f"  GPIO{pin['gpio']:<3} {pin['function']:<12} {pin['protocol_bus']:<8} {pin['device']}"
            )
    if plan["notes"]:
        lines.append("Notes:")
        for note in plan["notes"]:
            lines.append(f"  - {note}")
    print("\n".join(lines))
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    spec = _load_spec(args.spec)
    try:
        chip = load_chip(spec.target)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    report = validate_pinmap(spec, chip)
    if args.json:
        payload = report.to_dict()
        if report.errors:
            payload["hints"] = [hint.to_dict() for hint in match_codes(["SPEC_PIN_REDLINE"])]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_report(report, chip))
        if report.errors:
            _show_hints(match_codes(["SPEC_PIN_REDLINE"]))
    return 0 if report.valid else 1


def _cmd_generate(args: argparse.Namespace) -> int:
    spec = _load_spec(args.spec)
    if getattr(args, "framework", None):
        spec.framework = args.framework
    try:
        chip = load_chip(spec.target)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    report = validate_pinmap(spec, chip)
    if not report.valid:
        print("Refusing to generate: validation errors found.", file=sys.stderr)
        for issue in report.errors:
            print(f"  [ERROR] GPIO{issue.gpio}: {issue.message} ({issue.code})", file=sys.stderr)
        hints = match_codes(["SPEC_PIN_REDLINE"])
        if hints:
            print("\n" + render_hints(hints), file=sys.stderr)
        return 1

    for issue in report.warnings:
        print(f"WARNING: {issue.message} ({issue.code})", file=sys.stderr)

    output = Path(args.output)
    if output.exists() and any(output.iterdir()) and not args.force:
        print(f"ERROR: {output} is not empty (use --force)", file=sys.stderr)
        return 2

    try:
        result = generate_project_result(
            spec, chip, allow_unsupported=args.allow_unsupported
        )
    except UnsupportedCapabilityError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    for warning in result.warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    for relative, content in result.files.items():
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        print(f"wrote {destination}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    result = compile_project(
        args.path,
        args.framework,
        args.target,
        timeout=args.timeout,
        docker=args.docker,
        image=args.image,
    )
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        status = "OK" if result.ok else "FAILED"
        print(f"Build {status}: {result.command}")
        if result.error:
            print(f"  {result.error}")
        if result.output:
            tail = "\n".join(result.output.splitlines()[-15:])
            print(tail)
        if not result.ok:
            hints = classify_log(
                f"{result.error or ''}\n{result.output or ''}", stage="build"
            )
            if hints:
                print("\nSuggestions:")
                _show_hints(hints)
    return 0 if result.ok else 1


def _cmd_knowledge(args: argparse.Namespace) -> int:
    source = getattr(args, "source", "auto")
    try:
        if source == "rag":
            results = normalize_rag_results(search(args.query, kind=args.kind, top_n=args.top))
        elif source == "local":
            results = search_local(args.query, limit=args.top)
        else:
            results, used = search_auto(
                args.query, top_n=args.top, kind=args.kind, local_limit=args.top
            )
            if not args.json:
                print(f"(source: {used})")
    except RagUnavailable as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print("No results.")
        return 0
    for index, item in enumerate(results, 1):
        title = item.get("title") or item.get("id") or "(unknown)"
        score = item.get("score", 0)
        kind = item.get("kind", "?")
        print(f"{index}. [{score}] {title} ({kind})")
        path = item.get("path")
        if path:
            print(f"   path: {path}")
        text = (item.get("snippet") or "").strip().replace("\n", " ")
        if text:
            print(f"   {text[:220]}")
    return 0


def _cmd_device_info(args: argparse.Namespace) -> int:
    try:
        health = serial_health(
            args.port,
            probe=args.probe,
            read_boot=not args.no_read,
            duration=args.duration,
            reset=args.reset,
        )
    except DeviceError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        _show_hints(match_codes(["PORT_NOT_ENUMERATED"]))
        return 2

    if args.json:
        print(json.dumps(health.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"Port:        {health.port}")
        print(f"Present:     {'yes' if health.present else 'no'}")
        print(f"VID:PID:     {health.vid_pid or '-'}")
        print(f"Serial:      {health.serial_number or '-'}")
        print(f"Openable:    {health.openable if health.openable is not None else 'unknown'}")
        print(f"Chip:        {health.chip or '-'}")
        print(f"MAC:         {health.mac or '-'}")
        boot_line = next(
            (
                line
                for line in health.recent_lines
                if "boot:0x" in line or "waiting for download" in line
            ),
            None,
        )
        print(f"Boot:        {boot_line or '-'}")
        print(f"State:       {health.state}")
        if health.error:
            print(f"Error:       {health.error}")
        if health.recent_lines:
            print("Recent lines:")
            for line in health.recent_lines[-5:]:
                print(f"  {line}")
        if health.state == "download":
            _show_hints(match_codes(["BOOT_DOWNLOAD_MODE"]))
        elif not health.present:
            _show_hints(match_codes(["PORT_NOT_ENUMERATED"]))
        elif health.openable is False:
            _show_hints(match_codes(["PORT_BUSY"]))
    return 0 if health.present and health.openable is not False else 1


def _cmd_device_detect(args: argparse.Namespace) -> int:
    if args.probe:
        if not args.port:
            print("ERROR: --probe requires --port", file=sys.stderr)
            return 2
        try:
            info = probe_chip(args.port)
        except DeviceError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(f"Port: {info['port']}")
            print(f"Chip: {info.get('chip') or 'unknown'}")
            print(f"MAC:  {info.get('mac') or 'unknown'}")
        return 0

    ports = list_ports()
    if args.json:
        print(json.dumps([port.to_dict() for port in ports], ensure_ascii=False, indent=2))
    elif not ports:
        print("No serial ports detected.")
        ghosts = ghost_ports()
        codes = ["PORT_NOT_ENUMERATED"] if ghosts else ["FLASH_NO_PRESENT_PORT"]
        if ghosts:
            codes.append("PORT_GHOST")
        _show_hints(match_codes(codes))
    else:
        for port in ports:
            suffix = f" - {port.description}" if port.description else ""
            print(f"{port.device}{suffix}")
    return 0


def _cmd_flash(args: argparse.Namespace) -> int:
    if not args.yes and not args.dry_run:
        print(
            "ERROR: flashing requires --yes (use --dry-run to preview the command).",
            file=sys.stderr,
        )
        return 2
    result = flash_device(
        args.path,
        framework=args.framework,
        port=args.port,
        target=args.target,
        baud=args.baud,
        yes=args.yes,
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        status = "DRY-RUN" if result.dry_run else ("OK" if result.ok else "FAILED")
        print(f"Flash {status}: {result.command}")
        if result.error:
            print(f"  {result.error}")
        if result.output:
            print("\n".join(result.output.splitlines()[-15:]))
        if not result.ok:
            codes = [] if list_ports() else ["FLASH_NO_PRESENT_PORT"]
            hints = classify_log(
                f"{result.error or ''}\n{result.output or ''}", stage="flash", codes=codes
            )
            if hints:
                print("\nSuggestions:")
                _show_hints(hints)
    return 0 if result.ok else 1


def _cmd_monitor(args: argparse.Namespace) -> int:
    try:
        return monitor(
            args.port, args.baud, args.framework, args.path, reset=args.reset
        )
    except DeviceError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        codes = [] if list_ports() else ["FLASH_NO_PRESENT_PORT"]
        hints = classify_log(str(exc), stage="monitor", codes=codes)
        if hints:
            print("\nSuggestions:", file=sys.stderr)
            print(render_hints(hints), file=sys.stderr)
        return 2


def _show_hints(hints) -> None:
    text = render_hints(hints)
    if text:
        print(text)


def _cmd_skills(args: argparse.Namespace) -> int:
    command = getattr(args, "skills_command", "list")
    source = getattr(args, "source", None)
    skill_type = getattr(args, "type", None)
    limit = getattr(args, "limit", 20)

    if command == "show":
        entry = get_skill(args.id)
        if not entry:
            print(f"ERROR: skill not found: {args.id}", file=sys.stderr)
            return 2
        if args.json:
            payload = dict(entry)
            payload["absolute_path"] = str(skill_path(entry))
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{entry['id']} [{entry['type']}] ({entry['source']})")
            print(entry["description"])
            print(f"path: {skill_path(entry)}")
            if getattr(args, "full", False):
                print("")
                print(read_skill(entry))
        return 0

    if command == "search":
        entries = search_skills(args.query, limit=limit, source=source, skill_type=skill_type)
    else:
        entries = list_skills(
            source=source,
            skill_type=skill_type,
            query=getattr(args, "query", None),
            limit=limit,
        )

    if args.json:
        print(json.dumps(entries, ensure_ascii=False, indent=2))
        return 0
    if not entries:
        print("No skills found.")
        return 0
    for entry in entries:
        print(f"{entry['id']:<48} [{entry['type']:<9}] {entry['source']}")
        print(f"  {entry['description'][:140]}")
    return 0


def _cmd_explain(args: argparse.Namespace) -> int:
    hint = get_hint(args.target)
    if hint:
        entry = get_skill(hint.skill) if hint.skill else None
        if args.json:
            payload = hint.to_dict()
            if entry:
                payload["skill_entry"] = entry
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(render_hints([hint]))
            if entry:
                print(f"skill: {entry['id']} ({entry['source']}) -> {skill_path(entry)}")
        return 0

    doc = get_doc(args.target)
    if doc:
        if args.json:
            payload = dict(doc)
            payload["absolute_path"] = str(doc_path(doc))
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"{doc['id']} [{doc['type']}] ({doc['source']})")
            print(doc.get("description", ""))
            print(f"path: {doc_path(doc)}")
            if args.full:
                print("")
                print(read_doc(doc))
        return 0

    entry = get_skill(args.target)
    if not entry:
        suggestions = search_skills(args.target, limit=5)
        if args.json:
            print(json.dumps({"error": "not found", "suggestions": suggestions}, ensure_ascii=False, indent=2))
        else:
            print(f"No hint or skill matched '{args.target}'.")
            if suggestions:
                print("Did you mean: " + ", ".join(item["id"] for item in suggestions))
        return 1

    if args.json:
        payload = dict(entry)
        payload["absolute_path"] = str(skill_path(entry))
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"{entry['id']} [{entry['type']}] ({entry['source']})")
        print(entry["description"])
        print(f"path: {skill_path(entry)}")
        if args.full:
            print("")
            print(read_skill(entry))
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    result = run_doctor(
        args.project,
        args.port,
        build=args.build,
        target=args.target,
        serial=args.serial,
    )
    hints = match_codes(result["hint_codes"])
    if args.json:
        payload = dict(result)
        payload["hints"] = [hint.to_dict() for hint in hints]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("Doctor")
        for check in result["checks"]:
            print(f"[{check['status'].upper()}] {check['code']}: {check['message']}")
            for evidence in check["evidence"]:
                print(f"  {evidence}")
        if hints:
            print("\nSuggestions:")
            _show_hints(hints)
        else:
            print("\nNo issues detected.")
    return 0 if not any(check["status"] == "error" for check in result["checks"]) else 1


def _cmd_troubleshoot(args: argparse.Namespace) -> int:
    text = ""
    if args.text:
        text = args.text
    elif args.log:
        path = Path(args.log)
        if not path.exists():
            print(f"ERROR: log not found: {path}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8", errors="replace")
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        print("ERROR: provide --log, --text, or pipe a log", file=sys.stderr)
        return 2

    hints = classify_log(text, stage=args.stage, codes=args.code or [], limit=args.limit)
    if args.json:
        print(json.dumps([hint.to_dict() for hint in hints], ensure_ascii=False, indent=2))
        return 0 if hints else 1
    if hints:
        _show_hints(hints)
        return 0

    related = search_skills(text, limit=5)
    if related:
        print("No matching hints. Related skills:")
        for entry in related:
            print(f"- {entry['id']} [{entry['type']}]")
            if entry.get("description"):
                print(f"  {entry['description']}")
            print(f"  $ esp32-agent skills show {entry['id']} --full")
        return 0

    print("No matching hints or skills.")
    return 1


def _cmd_tools(args: argparse.Namespace) -> int:
    print(json.dumps(detect_tools(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="esp32-agent",
        description="Natural-language ESP32 agent: facts, validation, codegen, build.",
    )
    parser.add_argument("--version", action="version", version=f"esp32-agent {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("chips", help="List supported chips")
    p.set_defaults(handler=_cmd_chips)

    p = sub.add_parser("chip", help="Show chip facts")
    p.add_argument("target")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_chip)

    p = sub.add_parser("plan", help="Turn a natural-language request into a spec")
    p.add_argument("text")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_plan)

    p = sub.add_parser("validate", help="Validate a project spec")
    p.add_argument("spec")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_validate)

    p = sub.add_parser(
        "generate", help="Generate Arduino/ESP-IDF/MicroPython project files"
    )
    p.add_argument("spec")
    p.add_argument("-o", "--output", required=True)
    p.add_argument(
        "--framework", choices=["arduino", "espidf", "micropython", "esphome"]
    )
    p.add_argument(
        "--allow-unsupported",
        action="store_true",
        help="Generate a scaffold with TODO instead of rejecting unsupported devices",
    )
    p.add_argument("--force", action="store_true")
    p.set_defaults(handler=_cmd_generate)

    p = sub.add_parser("build", help="Compile a generated project")
    p.add_argument("path")
    p.add_argument("--framework", choices=["arduino", "espidf"], default="arduino")
    p.add_argument("--target")
    p.add_argument("--docker", action="store_true", help="Build ESP-IDF in the official Docker image")
    p.add_argument("--image", default="espressif/idf:release-v5.3", help="Docker image for --docker")
    p.add_argument("--timeout", type=int, default=900, help="Build timeout in seconds")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_build)

    p = sub.add_parser("tools", help="Show detected build tools")
    p.set_defaults(handler=_cmd_tools)

    p = sub.add_parser("device", help="Detect serial ports and probe chips")
    dsub = p.add_subparsers(dest="device_command", required=True)
    d = dsub.add_parser("detect", help="List serial ports")
    d.add_argument("--json", action="store_true")
    d.add_argument("--probe", action="store_true", help="Run esptool flash_id on --port")
    d.add_argument("--port")
    d.set_defaults(handler=_cmd_device_detect)

    i = dsub.add_parser("info", help="Inspect one serial port")
    i.add_argument("--port", default="auto")
    i.add_argument("--probe", action="store_true", help="Run esptool flash_id")
    i.add_argument("--no-read", action="store_true", help="Skip reading a serial window")
    i.add_argument("--reset", action="store_true", help="Pulse DTR/RTS before reading")
    i.add_argument("--duration", type=float, default=2.0, help="Serial read window in seconds")
    i.add_argument("--json", action="store_true")
    i.set_defaults(handler=_cmd_device_info)

    p = sub.add_parser("flash", help="Flash a generated project")
    p.add_argument("path")
    p.add_argument("--port", default="auto")
    p.add_argument("--framework", choices=["arduino", "espidf"], default="arduino")
    p.add_argument("--target")
    p.add_argument("--baud", type=int, default=460800)
    p.add_argument("--yes", action="store_true", help="Confirm flashing")
    p.add_argument("--dry-run", action="store_true", help="Print the command without running it")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_flash)

    p = sub.add_parser("monitor", help="Open the serial monitor")
    p.add_argument("--port", default="auto")
    p.add_argument("--baud", type=int, default=115200)
    p.add_argument("--framework", choices=["arduino", "espidf"])
    p.add_argument("--path")
    p.add_argument(
        "--reset",
        action="store_true",
        help="pulse EN before reading (UART/COM bridges only; skipped on USB-JTAG)",
    )
    p.set_defaults(handler=_cmd_monitor)

    type_choices = ["check", "playbook", "workflow", "advisory", "reference"]
    p = sub.add_parser("skills", help="Browse and search the vendored skill corpus")
    ssub = p.add_subparsers(dest="skills_command", required=True)
    s = ssub.add_parser("list", help="List skills")
    s.add_argument("--source")
    s.add_argument("--type", choices=type_choices)
    s.add_argument("--query")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--json", action="store_true")
    s.set_defaults(handler=_cmd_skills)
    s = ssub.add_parser("search", help="Search skills")
    s.add_argument("query")
    s.add_argument("--source")
    s.add_argument("--type", choices=type_choices)
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--json", action="store_true")
    s.set_defaults(handler=_cmd_skills)
    s = ssub.add_parser("show", help="Show a skill by id")
    s.add_argument("id")
    s.add_argument("--full", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(handler=_cmd_skills)

    p = sub.add_parser("explain", help="Explain a hint code or a skill")
    p.add_argument("target")
    p.add_argument("--full", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_explain)

    p = sub.add_parser("doctor", help="Diagnose ports, drivers, tools and project state")
    p.add_argument("--project")
    p.add_argument("--port")
    p.add_argument("--build", action="store_true", help="Also check build environment readiness")
    p.add_argument("--serial", action="store_true", help="Also inspect the serial port state")
    p.add_argument("--target", help="Expected target for --build (e.g. esp32s3)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_doctor)

    p = sub.add_parser("troubleshoot", help="Classify a build/flash/boot log")
    p.add_argument("--log")
    p.add_argument("--text")
    p.add_argument(
        "--stage",
        choices=["doctor", "build", "flash", "boot", "monitor", "validate", "generate"],
    )
    p.add_argument("--code", action="append", default=[])
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=_cmd_troubleshoot)

    p = sub.add_parser("knowledge", help="Query the esp-rag knowledge service")
    ksub = p.add_subparsers(dest="knowledge_command", required=True)
    s = ksub.add_parser("search", help="Search esp-rag")
    s.add_argument("query")
    s.add_argument("--kind", choices=["auto", "docs", "code"], default="auto")
    s.add_argument("--source", choices=["auto", "rag", "local"], default="auto")
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--json", action="store_true")
    s.set_defaults(handler=_cmd_knowledge)

    return parser


def _configure_console() -> None:
    """Use UTF-8 on Windows consoles so Chinese hints are not garbled."""
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv: Optional[List[str]] = None) -> int:
    _configure_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (RagUnavailable, DeviceError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
