#!/usr/bin/env python3
"""Standardized Fractal GitHub PR Title, Labels, and 7-Section Body Renderer (Zero-AI).

Enforces canonical lineage naming across all 6 levels (Project -> Slice -> Module ->
User Story -> Unit -> Construct) and all languages, rendering a complete,
machine-parseable and human-scannable PR description with zero LLM drift.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PR_TITLE_REGEX = re.compile(
    r"^\[(?P<project>[a-z0-9][a-z0-9_-]*)"
    r"/S(?P<slice>[0-9]+)"
    r"(?:/M(?P<module>[0-9]+)"
    r"(?:/US(?P<story>[0-9]+)"
    r"(?:/U(?P<unit>[0-9]+)"
    r"(?:/(?P<kind>fn|struct|enum|trait|sealed|protocol|class|macro|const|type):(?P<symbol>[A-Za-z0-9_.-]+))?)?)?)?"
    r"(?:#e(?P<epoch>[0-9]+))?\] "
    r"(?P<ctype>feat|fix|refactor|test|docs|chore)\((?P<scope>[a-z0-9][a-z0-9_-]*)\): "
    r"(?P<summary>.{5,120})$"
)


def build_lineage_path(meta: dict[str, Any]) -> str:
    parts = [meta["project"], meta["slice_id"]]
    for key in ("module_id", "story_id", "unit_id"):
        if meta.get(key):
            parts.append(meta[key])
    if meta.get("construct_kind") and meta.get("symbol"):
        parts.append(f"{meta['construct_kind']}:{meta['symbol']}")
    path = "/".join(parts)
    epoch = int(meta.get("epoch", 1))
    if epoch > 1:
        path = f"{path}#e{epoch}"
    return path


def render_pr_title(meta: dict[str, Any]) -> str:
    lineage = build_lineage_path(meta)
    ctype = meta.get("commit_type", "fix" if int(meta.get("epoch", 1)) > 1 else "feat")
    scope = meta.get("scope", "core")
    summary = meta["summary"].strip()
    return f"[{lineage}] {ctype}({scope}): {summary}"


def render_pr_labels(meta: dict[str, Any]) -> list[str]:
    labels = [
        f"tier:{meta.get('tier', 'L5')}",
        f"slice:{meta['slice_id']}",
        f"lang:{meta.get('language', 'polyglot')}",
        f"epoch:{int(meta.get('epoch', 1))}",
    ]
    if meta.get("module_id"):
        labels.append(f"module:{meta['module_id']}")
    if meta.get("construct_kind"):
        labels.append(f"kind:{meta['construct_kind']}")
    return labels


def render_pr_markdown(meta: dict[str, Any], gate_report: dict[str, Any] | None = None) -> str:
    lineage_chain = " -> ".join(
        filter(
            None,
            [
                meta["project"],
                meta["slice_id"],
                meta.get("module_id"),
                meta.get("story_id"),
                meta.get("unit_id"),
                f"{meta['construct_kind']}:{meta['symbol']}" if meta.get("symbol") else None,
            ],
        )
    )
    epoch = int(meta.get("epoch", 1))
    behavior = meta.get("behavior", {})
    ops = behavior.get("operations", [])
    non_goals = behavior.get("non_goals", [])
    trace = meta.get("traceability", {})
    deps = meta.get("dependencies", {})
    review = meta.get("review_guide", {})

    lines: list[str] = [
        "## 1. Fractal Lineage & Promotion Path",
        "",
        "| Field | Value |",
        "| :--- | :--- |",
        f"| **Lineage** | `{lineage_chain}` |",
        f"| **Tier / Language** | `{meta.get('tier', 'L5')}` / `{meta.get('language', 'polyglot')}` |",
        f"| **Promotion Target** | `{meta.get('branch', '')}` -> `{meta.get('parent_branch', 'main')}` |",
        f"| **Parent PR** | {meta.get('parent_pr_url', 'N/A')} |",
        f"| **Epoch** | `#e{epoch}` |",
        "",
        "## 2. Detailed Behavior (What This Does)",
        "",
        f"**Responsibility**: {behavior.get('responsibility', meta.get('summary', ''))}",
        "",
        "**Step-by-Step Operations**:",
    ]
    if ops:
        for op in ops:
            lines.append(f"- {op}")
    else:
        lines.append("- Implements the scoped contract behavior verified by unit tests.")

    if non_goals:
        lines.append("")
        lines.append("**Explicit Non-Goals**:")
        for ng in non_goals:
            lines.append(f"- {ng}")

    lines.extend(
        [
            "",
            "## 3. Design & Spec Traceability",
            "",
            f"- **Construct Decision**: `{meta.get('dmn_construct_rule', 'DMN-C01')}` — {meta.get('dmn_rationale', 'Standard contract slot')}",
            f"- **Implements**: `{', '.join(trace.get('implements', [])) or 'N/A'}`",
            f"- **Verifies**: `{', '.join(trace.get('verifies', [])) or 'N/A'}`",
            f"- **Mitigates**: `{', '.join(trace.get('mitigates', [])) or 'N/A'}`",
            f"- **Blueprint Portal Deep Link**: {meta.get('portal_deep_link', 'Run `scripts/build_review_site.py`')}",
            "",
            "## 4. Dependencies & Disjoint Owned Files",
            "",
            f"- **Depends On**: `{', '.join(deps.get('depends_on', [])) or 'None (Root Contract)'}`",
            f"- **Unblocks**: `{', '.join(deps.get('unblocks', [])) or 'Parent tier review'}`",
            f"- **Owned Files**: `{', '.join(meta.get('owned_files', [])) or meta.get('file_path', 'N/A')}`",
            "",
            "## 5. Deterministic Quality Gate Scorecard",
            "",
        ]
    )

    if gate_report and gate_report.get("gates"):
        lines.append("| Gate | Status | Details |")
        lines.append("| :--- | :--- | :--- |")
        for gname, ginfo in gate_report["gates"].items():
            status = "PASS" if ginfo.get("passed", False) else "FAIL"
            detail = ginfo.get("summary", "")
            lines.append(f"| `{gname}` | **{status}** | {detail} |")
    else:
        lines.append("- Run `scripts/deterministic_gate.py` to populate live gate results.")

    lines.extend(
        [
            "",
            "## 6. Human Review Guide",
            "",
            f"- **Review Stage**: `{review.get('stage', 'Stage 2 — Risk-Weighted Core')}`",
            f"- **Composite Risk Score**: `{review.get('risk_score', 0)}/100`",
            f"- **Estimated Review Time**: `{review.get('estimated_minutes', 4)} min`",
            f"- **Inspect First**: {review.get('inspect_first', 'Public signature, error variants, and boundary tests.')}",
        ]
    )

    history = meta.get("rejection_history", [])
    if epoch > 1 or history:
        lines.extend(["", "## 7. Rejection & Regeneration History", ""])
        for entry in history:
            lines.append(
                f"- **Epoch `#e{entry.get('epoch', 1)}`** ({entry.get('reviewer', 'Human')}): "
                f"{entry.get('reason', '')} -> Delta: {entry.get('delta_summary', 'Updated')}"
            )

    return "\n".join(lines) + "\n"


def lint_title(title: str) -> dict[str, Any]:
    m = PR_TITLE_REGEX.match(title.strip())
    if not m:
        return {
            "valid": False,
            "title": title,
            "error": (
                "Title must match [<project>/S<n>(/M<n>(/US<n>(/U<n>(/<kind>:<symbol>))))(#e<n>)] "
                "<feat|fix|refactor|test|docs|chore>(<scope>): <summary>"
            ),
        }
    return {"valid": True, "title": title, "parsed": m.groupdict()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Standardized Fractal GitHub PR Renderer & Linter")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ren = sub.add_parser("render", help="Render canonical PR title, labels, and 7-section body")
    p_ren.add_argument("--meta", type=Path, required=True)
    p_ren.add_argument("--gate-report", type=Path, default=None)
    p_ren.add_argument("--out-json", type=Path, default=None)
    p_ren.add_argument("--out-md", type=Path, default=None)

    p_lint = sub.add_parser("lint-title", help="Validate a PR title against Gate G-Docs fractal naming")
    p_lint.add_argument("--title", type=str, required=True)

    args = parser.parse_args()
    if args.cmd == "lint-title":
        res = lint_title(args.title)
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1

    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    gate = json.loads(args.gate_report.read_text(encoding="utf-8")) if args.gate_report else None
    title = render_pr_title(meta)
    labels = render_pr_labels(meta)
    body = render_pr_markdown(meta, gate)

    check = lint_title(title)
    if not check["valid"]:
        print(json.dumps(check, indent=2), file=sys.stderr)
        return 1

    result = {"title": title, "labels": labels, "body": body}
    if args.out_md:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(body, encoding="utf-8")
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    else:
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
