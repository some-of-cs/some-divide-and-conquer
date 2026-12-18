#!/usr/bin/env python3
"""Phase 1.75 Polyglot Compiling Skeleton Verifier (Zero-AI).

Verifies 1:1 bijection between planned Level-5 construct contracts (JSON or YAML)
and pre-allocated typed-hole markers in source files across Rust, Kotlin, Swift,
TypeScript, Go, and Python. Optionally runs each active language adapter's
skeleton compile/typecheck command.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_simple_yaml_or_json(path: Path) -> dict[str, Any]:
    """Load JSON or a clean subset of YAML with stdlib fallback."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {}
    except ImportError:
        pass

    data: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, data)]
    for raw_line in text.splitlines():
        stripped = raw_line.split("#", 1)[0].rstrip()
        if not stripped.strip() or stripped.strip().startswith("- "):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        target = stack[-1][1]
        if not val:
            child: dict[str, Any] = {}
            target[key] = child
            stack.append((indent, child))
        else:
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            elif val.lower() == "true":
                val = True  # type: ignore[assignment]
            elif val.lower() == "false":
                val = False  # type: ignore[assignment]
            elif val.lower() == "null":
                val = None  # type: ignore[assignment]
            target[key] = val
    return data


def load_adapters(adapters_path: Path) -> dict[str, Any]:
    raw = json.loads(adapters_path.read_text(encoding="utf-8"))
    return raw.get("adapters", {})


def collect_contracts(contracts_dir: Path) -> list[dict[str, Any]]:
    contracts: list[dict[str, Any]] = []
    if not contracts_dir.exists():
        return contracts
    for ext in ("*.yaml", "*.yml", "*.json"):
        for file_path in sorted(contracts_dir.rglob(ext)):
            parsed = _load_simple_yaml_or_json(file_path)
            lineage = parsed.get("lineage", {}) if isinstance(parsed.get("lineage"), dict) else {}
            slot_id = lineage.get("slot_id") or parsed.get("slot_id") or parsed.get("fn_id")
            if not slot_id:
                continue
            contracts.append(
                {
                    "contract_file": str(file_path),
                    "slot_id": str(slot_id),
                    "language": str(parsed.get("language", "rust")).lower(),
                    "construct_kind": str(parsed.get("construct_kind", "fn")).lower(),
                    "why_generics_insufficient": parsed.get("why_generics_insufficient"),
                    "file_path": str(parsed.get("file_path", "")),
                    "symbol": str(parsed.get("symbol", "")),
                    "unit_id": str(lineage.get("unit_id") or parsed.get("unit_id", "")),
                }
            )
    return contracts


def scan_typed_holes(repo_root: Path, adapters: dict[str, Any]) -> dict[str, list[str]]:
    """Return mapping of slot_id -> list of relative file paths containing its typed hole."""
    ext_to_regex: dict[str, re.Pattern[str]] = {}
    for adapter in adapters.values():
        pattern = re.compile(adapter["typed_hole_regex"])
        for ext in adapter.get("file_extensions", []):
            ext_to_regex[ext] = pattern

    found: dict[str, list[str]] = {}
    skip_dirs = {".git", "node_modules", "target", "build", ".build", ".venv", "__pycache__", "dist"}
    for path in repo_root.rglob("*"):
        if any(part in skip_dirs for part in path.parts):
            continue
        if not path.is_file():
            continue
        pattern = ext_to_regex.get(path.suffix.lower())
        if not pattern:
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = path.relative_to(repo_root).as_posix()
        for match in pattern.finditer(content):
            slot_id = match.group(1)
            found.setdefault(slot_id, []).append(rel)
    return found


def verify_skeleton(
    repo_root: Path,
    contracts_dir: Path,
    adapters_path: Path,
    run_compile: bool = False,
) -> dict[str, Any]:
    adapters = load_adapters(adapters_path)
    contracts = collect_contracts(contracts_dir)
    holes_by_slot = scan_typed_holes(repo_root, adapters)

    planned_ids = {c["slot_id"] for c in contracts}
    found_ids = set(holes_by_slot.keys())

    missing_holes: list[dict[str, Any]] = []
    misplaced_holes: list[dict[str, Any]] = []
    duplicate_holes: list[dict[str, Any]] = []
    macro_rationale_violations: list[dict[str, Any]] = []
    ownership_conflicts: list[dict[str, Any]] = []

    file_owners: dict[str, set[str]] = {}
    active_languages: set[str] = set()

    for c in contracts:
        slot_id = c["slot_id"]
        lang = c["language"]
        active_languages.add(lang)
        expected_file = c["file_path"]
        unit_id = c["unit_id"]

        if expected_file and unit_id:
            file_owners.setdefault(expected_file, set()).add(unit_id)

        if c["construct_kind"] == "macro" and not c.get("why_generics_insufficient"):
            macro_rationale_violations.append(
                {
                    "slot_id": slot_id,
                    "reason": "Macro construct requires non-empty why_generics_insufficient rationale.",
                }
            )

        locations = holes_by_slot.get(slot_id, [])
        if not locations:
            missing_holes.append({"slot_id": slot_id, "expected_file": expected_file, "language": lang})
        elif len(locations) > 1:
            duplicate_holes.append({"slot_id": slot_id, "locations": locations})
        elif expected_file and locations[0] != expected_file:
            misplaced_holes.append(
                {"slot_id": slot_id, "expected_file": expected_file, "actual_file": locations[0]}
            )

    orphan_holes = [
        {"slot_id": sid, "locations": holes_by_slot[sid]}
        for sid in sorted(found_ids - planned_ids)
    ]

    for fpath, units in sorted(file_owners.items()):
        if len(units) > 1:
            ownership_conflicts.append({"file_path": fpath, "conflicting_units": sorted(units)})

    compile_results: list[dict[str, Any]] = []
    compile_failed = False
    if run_compile:
        for lang in sorted(active_languages):
            adapter = adapters.get(lang)
            if not adapter:
                compile_results.append({"language": lang, "ok": False, "error": "Unknown language adapter"})
                compile_failed = True
                continue
            cmd = adapter["skeleton_verify_cmd"]
            proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
            ok = proc.returncode == 0
            if not ok:
                compile_failed = True
            compile_results.append(
                {
                    "language": lang,
                    "command": cmd,
                    "exit_code": proc.returncode,
                    "ok": ok,
                    "stderr_tail": proc.stderr[-800:],
                }
            )

    passed = (
        len(contracts) > 0
        and not missing_holes
        and not misplaced_holes
        and not duplicate_holes
        and not orphan_holes
        and not macro_rationale_violations
        and not ownership_conflicts
        and not compile_failed
    )

    return {
        "schema_version": "2.1.0",
        "passed": passed,
        "planned_slots": len(contracts),
        "found_typed_holes": len(found_ids),
        "active_languages": sorted(active_languages),
        "missing_holes": missing_holes,
        "misplaced_holes": misplaced_holes,
        "duplicate_holes": duplicate_holes,
        "orphan_holes": orphan_holes,
        "macro_rationale_violations": macro_rationale_violations,
        "ownership_conflicts": ownership_conflicts,
        "compile_results": compile_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 1.75 Polyglot Compiling Skeleton Verifier")
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--contracts-dir", type=Path, required=True)
    parser.add_argument(
        "--adapters",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "schemas" / "language-adapters.json",
    )
    parser.add_argument("--run-compile", action="store_true", help="Run each active adapter's compile check")
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    report = verify_skeleton(args.repo_root, args.contracts_dir, args.adapters, args.run_compile)
    payload = json.dumps(report, indent=2)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
