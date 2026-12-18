#!/usr/bin/env python3
"""Zero-AI Review Decision Processor (Independent AI Review -> Human Approve Merge Up | Reject Patch Inject).

Drains `.agents/reviews/decisions-queue.jsonl` emitted by the Blueprint Review Portal:
  - On `approve`: enforces that an independent AI reviewer subagent
    (`reviewer_agent_id != implementer_agent_id`) issued `APPROVED` after the
    Implement -> Review -> Patch cycle, validates exact `head_sha`, then merges
    `branch` into `parent_branch` (L5->L4->L3->L2->L1->main) and updates `task-graph.json`.
  - On `reject`: records structured feedback in `.agents/reviews/human-review-feedback.json`
    and calls `task_dag_compiler.expand_patch` to atomically inject `(patch -> re-review)`
    for the next epoch without blocking sibling work.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_dag_compiler  # noqa: E402


def _git_rev_parse(repo_root: Path, ref: str) -> str:
    proc = subprocess.run(
        ["git", "rev-parse", ref], cwd=repo_root, capture_output=True, text=True, check=False
    )
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _git_merge_up(repo_root: Path, branch: str, parent_branch: str, node_id: str) -> None:
    for cmd in (
        ["git", "checkout", parent_branch],
        ["git", "merge", "--no-ff", branch, "-m", f"merge({node_id}): approve {branch} -> {parent_branch}"],
    ):
        proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Git command failed ({' '.join(cmd)}): {proc.stderr.strip()}")


def process_decisions(
    decisions_path: Path,
    graph_path: Path,
    feedback_path: Path,
    repo_root: Path | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    feedback: list[dict[str, Any]] = (
        json.loads(feedback_path.read_text(encoding="utf-8")) if feedback_path.exists() else []
    )

    lines = [
        ln.strip()
        for ln in decisions_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    results: list[dict[str, Any]] = []

    for line in lines:
        dec = json.loads(line)
        action = dec["action"]
        task_id = dec["task_id"]
        branch = dec["branch"]
        parent_branch = dec["parent_branch"]
        expected_sha = dec.get("head_sha", "")

        if action == "approve":
            ai_rev = dec.get("ai_review", {})
            impl_id = str(ai_rev.get("implementer_agent_id", "")).strip()
            rev_id = str(ai_rev.get("reviewer_agent_id", "")).strip()
            verdict = str(ai_rev.get("verdict", "")).upper()
            if impl_id and rev_id and impl_id == rev_id:
                results.append(
                    {
                        "node_id": dec["node_id"],
                        "action": "approve",
                        "status": "BLOCKED_SELF_REVIEW_VIOLATION",
                        "reason": "Implementer agent cannot judge its own code; requires independent reviewer subagent.",
                    }
                )
                continue
            if verdict != "APPROVED" or not rev_id:
                results.append(
                    {
                        "node_id": dec["node_id"],
                        "action": "approve",
                        "status": "BLOCKED_AI_REVIEW_REQUIRED",
                        "reason": "Independent AI Reviewer must issue APPROVED after Implement -> Review -> Patch loop before human merge-up.",
                    }
                )
                continue

            if not dry_run and repo_root is not None:
                live_sha = _git_rev_parse(repo_root, branch)
                if expected_sha and live_sha and not live_sha.startswith(expected_sha):
                    results.append(
                        {
                            "node_id": dec["node_id"],
                            "status": "BLOCKED_STALE_SHA",
                            "expected_sha": expected_sha,
                            "live_sha": live_sha,
                        }
                    )
                    continue
                _git_merge_up(repo_root, branch, parent_branch, dec["node_id"])

            if task_id in graph["nodes"]:
                graph["nodes"][task_id]["status"] = "MERGED"
                graph = task_dag_compiler._refresh_graph_metrics(graph)
            results.append(
                {
                    "node_id": dec["node_id"],
                    "action": "approve",
                    "status": "MERGED_DRY_RUN" if dry_run else "MERGED",
                    "merged_into": parent_branch,
                }
            )

        elif action == "reject":
            reason = dec.get("reason", "Human review rejection")
            mode = dec.get("mode", "patch")
            feedback.append(
                {
                    "timestamp": dec.get("timestamp", ""),
                    "node_id": dec["node_id"],
                    "task_id": task_id,
                    "epoch": dec.get("epoch", 1),
                    "mode": mode,
                    "pin": dec.get("pin", ""),
                    "reason": reason,
                }
            )
            graph = task_dag_compiler.expand_patch(graph, task_id, reason=reason, mode=mode)
            wal_entry = graph["patch_wal"][-1]
            results.append(
                {
                    "node_id": dec["node_id"],
                    "action": "reject",
                    "status": "PATCH_INJECTED",
                    "patch_task": wal_entry["patch_task"],
                    "rereview_task": wal_entry["rereview_task"],
                    "epoch": wal_entry["epoch"],
                }
            )

    graph_path.write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    feedback_path.write_text(json.dumps(feedback, indent=2) + "\n", encoding="utf-8")
    return {"processed": len(results), "results": results, "graph_summary": graph["summary"]}


def main() -> int:
    parser = argparse.ArgumentParser(description="Process Blueprint Review Portal decisions")
    parser.add_argument("--decisions", type=Path, required=True)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument(
        "--feedback", type=Path, default=Path(".agents/reviews/human-review-feedback.json")
    )
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--execute-git", action="store_true", help="Execute real git merge commands")
    args = parser.parse_args()

    out = process_decisions(
        args.decisions,
        args.graph,
        args.feedback,
        repo_root=args.repo_root,
        dry_run=not args.execute_git,
    )
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
