#!/usr/bin/env python3
"""
Deterministic (Zero-AI) Pipeline State & Universal Repo Mode Router for some-divide-and-conquer v2.2.2.

Supports three repository modes automatically:
  - NON-DAC (Brownfield): Any existing codebase not yet using the plugin.
  - DAC-v1  (Legacy):     Repos using v1 checkpoints/user-stories without v2 Hybrid C / queue.sqlite.
  - DAC-v2  (Current):    Repos with v2 blueprint-tasks.json, lane-manifest.json, or queue.sqlite.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

MANIFEST_SIGNALS = {
    "Cargo.toml": "Rust",
    "package.json": "TypeScript/JavaScript",
    "pyproject.toml": "Python",
    "requirements.txt": "Python",
    "go.mod": "Go",
    "Package.swift": "Swift",
    "build.gradle.kts": "Kotlin",
    "build.gradle": "Java/Kotlin",
    "pom.xml": "Java",
}

SKIP_DIRS = {".git", "node_modules", "target", ".venv", "venv", "dist", "build", "__pycache__", ".next"}


def scan_brownfield_signals(repo: Path) -> dict[str, Any]:
    languages: list[str] = []
    manifests: list[str] = []
    for filename, lang in MANIFEST_SIGNALS.items():
        if (repo / filename).exists():
            manifests.append(filename)
            if lang not in languages:
                languages.append(lang)

    source_files = 0
    test_dirs = 0
    for p in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_dir() and p.name.lower() in {"tests", "test", "__tests__", "spec"}:
            test_dirs += 1
        elif p.is_file() and p.suffix.lower() in {".rs", ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".kt", ".swift", ".java"}:
            source_files += 1

    has_ci = (repo / ".github" / "workflows").exists()
    has_spec = (repo / "docs" / "SPECIFICATION.md").exists()
    has_adoption_roadmap = (repo / "docs" / "V2_ADOPTION_ROADMAP.md").exists()
    return {
        "languages": languages or ["Unknown"],
        "manifests": manifests,
        "source_files": source_files,
        "has_tests": test_dirs > 0,
        "has_ci": has_ci,
        "has_spec": has_spec,
        "has_adoption_roadmap": has_adoption_roadmap,
    }


def read_queue_summary(queue_db: Path) -> dict[str, Any]:
    if not queue_db.exists():
        return {"present": False, "tasks_by_state": {}, "agents": []}
    conn = sqlite3.connect(str(queue_db))
    try:
        tasks_by_state: dict[str, int] = {}
        try:
            for state, cnt in conn.execute("SELECT state, COUNT(*) FROM tasks GROUP BY state"):
                tasks_by_state[str(state)] = int(cnt)
        except sqlite3.OperationalError:
            pass

        agents: list[dict[str, str]] = []
        try:
            for row in conn.execute("SELECT agent_id, role, model_name, effort_level FROM agents ORDER BY agent_id"):
                agents.append({
                    "agent_id": str(row[0]),
                    "role": str(row[1]),
                    "model_name": str(row[2]),
                    "effort_level": str(row[3]),
                })
        except sqlite3.OperationalError:
            pass
        return {"present": True, "tasks_by_state": tasks_by_state, "agents": agents}
    finally:
        conn.close()


def detect_repo_status(repo: Path) -> dict[str, Any]:
    repo = repo.resolve()
    brownfield = scan_brownfield_signals(repo)

    v2_tasks_json = repo / ".agents" / "v2" / "blueprint-tasks.json"
    v2_manifest = repo / ".agents" / "v2" / "lane-manifest.json"
    v2_queue_db = repo / ".agents" / "v2" / "queue.sqlite"
    alt_queue_db = repo / ".agents" / "queue.sqlite"
    queue_db = v2_queue_db if v2_queue_db.exists() else alt_queue_db
    v2_portal = repo / ".agents" / "review-portal" / "index.html"
    v2_decisions = repo / ".agents" / "review-portal" / "decisions-queue.jsonl"

    v1_checkpoints = list((repo / ".agents" / "checkpoints").glob("*/checkpoint.json")) if (repo / ".agents" / "checkpoints").exists() else []
    v1_stories_dir = repo / "docs" / "user-stories"
    has_v1_stories = v1_stories_dir.exists() and any(v1_stories_dir.rglob("*.md"))

    has_v2_artifacts = any(p.exists() for p in (v2_tasks_json, v2_manifest, queue_db))
    has_v1_artifacts = bool(v1_checkpoints) or has_v1_stories

    if has_v2_artifacts:
        mode = "DAC-v2"
    elif has_v1_artifacts:
        mode = "DAC-v1"
    else:
        mode = "NON-DAC"

    queue_info = read_queue_summary(queue_db)
    v2_gaps: list[str] = []
    if mode != "DAC-v2":
        v2_gaps = [
            "blueprint-tasks.json (atomic tasks + blocked_by + 5-Layer Validation)",
            "lane-manifest.json (Hybrid C GPU-Grid + Wave 0 topological ordering)",
            "dac-queue-d / queue.sqlite (Anti-Sybil agent-1..N + hard 403 self-review block)",
            "Zero-AI Blueprint Review Portal",
        ]

    if mode == "NON-DAC":
        if brownfield["source_files"] > 0 and not brownfield["has_adoption_roadmap"]:
            next_cmd = "/dac:adopt"
            next_reason = "Existing brownfield codebase detected; audit architecture, freeze stable code, and build v2 adoption roadmap."
        elif not brownfield["has_spec"]:
            next_cmd = "/dac:elicit"
            next_reason = "Greenfield repository with no docs/SPECIFICATION.md; start Phase 0.5 specification elicitation."
        else:
            next_cmd = "/dac:decompose"
            next_reason = "SPECIFICATION.md exists; decompose into L1-L5 hierarchy."
    elif mode == "DAC-v1":
        if not brownfield["has_adoption_roadmap"]:
            next_cmd = "/dac:adopt"
            next_reason = f"Legacy DAC-v1 repo ({len(v1_checkpoints)} checkpoint(s)); freeze shipped v1 modules and generate v2 migration roadmap."
        elif not v2_tasks_json.exists():
            next_cmd = "/dac:tasks"
            next_reason = "Adoption roadmap ready; define atomic v2 tasks with blocked_by dependencies and 5-Layer Validation."
        else:
            next_cmd = "/dac:materialize"
            next_reason = "Tasks defined; materialize Hybrid C GPU-Grid and Wave 0-first task cards."
    else:
        if not v2_tasks_json.exists() and not v2_manifest.exists():
            next_cmd = "/dac:tasks"
            next_reason = "Define atomic v2 tasks in .agents/v2/blueprint-tasks.json."
        elif not v2_manifest.exists():
            next_cmd = "/dac:materialize"
            next_reason = "Materialize Hybrid C GPU-Grid, Wave 0-first task cards, and BLOCKED BY Mind Maps."
        elif not queue_info["present"]:
            next_cmd = "/dac:queue"
            next_reason = "Start dac-queue-d, seed lane-manifest.json, and mint Anti-Sybil signup tickets."
        else:
            states = queue_info["tasks_by_state"]
            if states.get("PENDING", 0) > 0 or states.get("IN_PROGRESS", 0) > 0 or states.get("NEEDS_PATCH", 0) > 0:
                next_cmd = "/dac:run"
                next_reason = "Pending/active implementation tasks remain in queue; run parallel Implementers."
            elif states.get("IN_REVIEW", 0) > 0 or states.get("READY_FOR_REVIEW", 0) > 0:
                next_cmd = "/dac:review"
                next_reason = "Submitted tasks await independent AI Council review."
            elif not v2_portal.exists():
                next_cmd = "/dac:portal"
                next_reason = "Compile the Zero-AI Interactive Blueprint Review Portal for human sign-off."
            elif v2_decisions.exists() and v2_decisions.stat().st_size > 0:
                next_cmd = "/dac:merge"
                next_reason = "Drain approved decisions-queue.jsonl for cascading upward promotion to main."
            else:
                next_cmd = "/dac:status"
                next_reason = "All detected v2 gates appear complete or awaiting human decisions in the Review Portal."

    return {
        "repo": str(repo),
        "mode": mode,
        "brownfield": brownfield,
        "v1_checkpoints_count": len(v1_checkpoints),
        "v2_artifacts": {
            "blueprint_tasks": v2_tasks_json.exists(),
            "lane_manifest": v2_manifest.exists(),
            "queue_db": queue_info["present"],
            "review_portal": v2_portal.exists(),
        },
        "v2_gaps": v2_gaps,
        "queue": queue_info,
        "next_command": next_cmd,
        "next_reason": next_reason,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Universal Zero-AI DAC v2 Status & Next-Gate Router")
    parser.add_argument("action", choices=["status", "next"], default="status", nargs="?")
    parser.add_argument("--repo", default=".", help="Path to target repository")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args()

    report = detect_repo_status(Path(args.repo))
    if args.as_json:
        print(json.dumps(report, indent=2))
        return 0

    if args.action == "next":
        print(f"NEXT_COMMAND: {report['next_command']}")
        print(f"MODE:         {report['mode']}")
        print(f"REASON:       {report['next_reason']}")
        return 0

    bf = report["brownfield"]
    print(f"Repository:   {report['repo']}")
    print(f"Mode:         {report['mode']}")
    print(f"Languages:    {', '.join(bf['languages'])} ({bf['source_files']} source files)")
    print(f"Signals:      tests={bf['has_tests']} ci={bf['has_ci']} spec={bf['has_spec']} adoption_roadmap={bf['has_adoption_roadmap']}")
    if report["mode"] == "DAC-v1":
        print(f"v1 Legacy:    {report['v1_checkpoints_count']} module checkpoint(s)")
    if report["v2_gaps"]:
        print("v2 Gaps:")
        for gap in report["v2_gaps"]:
            print(f"  - {gap}")
    if report["queue"]["present"]:
        print(f"Queue States: {report['queue']['tasks_by_state']}")
        print(f"Agents:       {len(report['queue']['agents'])} registered")
    print(f"Next Command: {report['next_command']} — {report['next_reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
