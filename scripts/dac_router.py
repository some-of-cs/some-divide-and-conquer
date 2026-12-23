#!/usr/bin/env python3
"""Zero-AI Pipeline Command Router & Next-Stage Detector (/dac:status, /dac:next)."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any

STAGES = [
    ("elicit", "Phase 0.5 · Specification Elicitation (spec-elicitation)", "docs/SPECIFICATION.md"),
    ("decompose", "Phase 1.0 · Fractal Decomposition L1-L5 (spec-decomposition)", "docs/architecture/DECOMPOSITION_ROADMAP.md"),
    ("grill", "Phase 1.5 · Complex Algorithm & Docbase Grilling (spec-grilling)", ".agents/grilling/verification-ledger.json"),
    ("materialize", "Phase 1.75 · Hybrid C GPU-Grid Materializer", ".agents/dag/lane-manifest.json"),
    ("queue", "Phase 1.8 · Native Rust dac-queue-d Seeded", ".agents/dag/queue.sqlite"),
    ("run", "Phase 2.0 · Parallel Subagent Implementation", None),
    ("review", "Phase 3.0 · Independent AI Council Review (Zero Self-Review)", None),
    ("portal", "Phase 4.0 · Zero-AI Blueprint Review Portal", ".agents/reviews/portal/index.html"),
    ("merge", "Phase 5.0 · Deterministic Upward Tier Merge", ".agents/reviews/decisions-queue.jsonl"),
]


def inspect_queue(db_path: Path) -> dict[str, Any]:
    if not db_path.exists():
        return {"exists": False, "counts": {}, "agents": []}
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    counts = dict(cur.execute("SELECT status, COUNT(*) FROM tasks GROUP BY status").fetchall())
    agents = [
        {"agent_id": r[0], "role": r[1], "model": r[2], "effort": r[3]}
        for r in cur.execute("SELECT agent_id, assigned_role, model_name, effort_level FROM agents ORDER BY agent_number ASC").fetchall()
    ]
    conn.close()
    return {"exists": True, "counts": counts, "agents": agents}


def detect_next(repo_root: Path) -> dict[str, Any]:
    q = inspect_queue(repo_root / ".agents/dag/queue.sqlite")
    for cmd, label, artifact in STAGES[:5]:
        if artifact and not (repo_root / artifact).exists():
            return {"next_command": f"/dac:{cmd}", "alias": f"@dac-{cmd}", "stage": label, "queue": q}

    counts = q.get("counts", {})
    if counts.get("READY", 0) > 0 or counts.get("IN_PROGRESS", 0) > 0:
        return {"next_command": "/dac:run", "alias": "@dac-run", "stage": STAGES[5][1], "queue": q}
    if counts.get("IN_REVIEW", 0) > 0 or counts.get("REVIEWING", 0) > 0:
        return {"next_command": "/dac:review", "alias": "@dac-review", "stage": STAGES[6][1], "queue": q}
    if not (repo_root / ".agents/reviews/portal/index.html").exists():
        return {"next_command": "/dac:portal", "alias": "@dac-portal", "stage": STAGES[7][1], "queue": q}
    return {"next_command": "/dac:merge", "alias": "@dac-merge", "stage": STAGES[8][1], "queue": q}


def main() -> None:
    parser = argparse.ArgumentParser(description="Divide-and-Conquer /dac:* Pipeline Router")
    parser.add_argument("action", choices=["status", "next"], default="status", nargs="?")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    result = detect_next(Path(args.repo_root).resolve())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
