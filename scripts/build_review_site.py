#!/usr/bin/env python3
"""Zero-AI Interactive Blueprint Review Portal Compiler (SDAC v2.1.0).

Deterministically compiles blueprint contracts, gate reports, diffs, and Task DAG
into `blueprint-bundle.json` and copies the single reusable static SPA template
(`templates/blueprint-review-portal/`) to `--out-dir`. Never invokes any LLM.

Guided Human Review Roadmap algorithm:
  - 6-Stage Walkthrough (0 Macro Brief -> 1 Root Contracts -> 2 Risk-Weighted Core
    -> 3 Cross-Boundary Wiring -> 4 Tests -> 5 Mechanical/Generated)
  - Tarjan Strongly Connected Components (SCC) condensation + Max-Heap Kahn
    topological sort weighted by 0-100 Composite Risk Score:
      25% CogC + 25% JIT Churn + 20% Blast Radius + 20% Security + 10% Social
  - Auto-Session Splits every 55 min or 400 effective LOC
"""

from __future__ import annotations

import argparse
import heapq
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_pr_body  # noqa: E402

STAGE_LABELS = {
    0: "Stage 0 — Macro Brief",
    1: "Stage 1 — Root Contracts",
    2: "Stage 2 — Risk-Weighted Core Clusters",
    3: "Stage 3 — Cross-Boundary Wiring",
    4: "Stage 4 — Tests & Golden Vectors",
    5: "Stage 5 — Mechanical / Generated",
}

MAX_SESSION_MIN = 55.0
MAX_SESSION_LOC = 400


def compute_composite_risk(node: dict[str, Any]) -> int:
    """0-100 Composite Risk Score: 25% CogC + 25% Churn + 20% Blast + 20% Security + 10% Social."""
    cogc = min(100.0, float(node.get("cogc", 4)) * 6.5)
    churn = min(100.0, float(node.get("loc_changed", 30)) / 1.5)
    blast = min(100.0, float(len(node.get("unblocks", []))) * 22.0)
    sec = 100.0 if node.get("security_sensitive") else (60.0 if node.get("mitigates") else 10.0)
    social = min(100.0, float(node.get("prior_rejections", 0)) * 40.0 + 15.0)
    score = 0.25 * cogc + 0.25 * churn + 0.20 * blast + 0.20 * sec + 0.10 * social
    return int(round(max(0.0, min(100.0, score))))


def estimate_review_minutes(node: dict[str, Any], risk_score: int) -> float:
    """SmartBear/Cisco calibrated review pace (~300-400 LOC/hr adjusted by risk)."""
    loc = max(10, int(node.get("loc_changed", 35)))
    base_min = (loc / 350.0) * 60.0
    risk_mult = 1.0 + (risk_score / 200.0)
    return round(max(2.0, base_min * risk_mult), 1)


def classify_stage(node: dict[str, Any]) -> int:
    if node.get("stage") is not None:
        return int(node["stage"])
    if node.get("is_generated"):
        return 5
    if node.get("is_test"):
        return 4
    if node.get("is_root_contract"):
        return 1
    if node.get("is_wiring"):
        return 3
    return 2


def tarjan_scc(node_ids: list[str], adj: dict[str, list[str]]) -> list[list[str]]:
    index_counter = [0]
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        indices[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for w in adj.get(v, []):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            sccs.append(sorted(comp))

    for nid in sorted(node_ids):
        if nid not in indices:
            strongconnect(nid)
    return sccs


def order_roadmap(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order nodes by Stage -> Tarjan SCC Max-Heap Kahn Topological Sort by Risk Score."""
    by_id = {n["node_id"]: n for n in nodes}
    adj: dict[str, list[str]] = defaultdict(list)
    for n in nodes:
        nid = n["node_id"]
        for dep in n.get("depends_on", []):
            if dep in by_id and dep != nid:
                adj[dep].append(nid)

    sccs = tarjan_scc(list(by_id.keys()), adj)
    node_to_scc: dict[str, int] = {}
    cycle_nodes: set[str] = set()
    for idx, comp in enumerate(sccs):
        for nid in comp:
            node_to_scc[nid] = idx
            if len(comp) > 1:
                cycle_nodes.add(nid)

    scc_adj: dict[int, set[int]] = defaultdict(set)
    scc_in_deg = {i: 0 for i in range(len(sccs))}
    for src, dsts in adj.items():
        s_src = node_to_scc[src]
        for dst in dsts:
            s_dst = node_to_scc[dst]
            if s_src != s_dst and s_dst not in scc_adj[s_src]:
                scc_adj[s_src].add(s_dst)
                scc_in_deg[s_dst] += 1

    heap: list[tuple[int, int, int]] = []
    for sid, deg in scc_in_deg.items():
        if deg == 0:
            min_stage = min(by_id[nid]["stage"] for nid in sccs[sid])
            max_risk = max(by_id[nid]["risk_score"] for nid in sccs[sid])
            heapq.heappush(heap, (min_stage, -max_risk, sid))

    ordered_ids: list[str] = []
    while heap:
        _, _, sid = heapq.heappop(heap)
        comp_sorted = sorted(
            sccs[sid], key=lambda nid: (by_id[nid]["stage"], -by_id[nid]["risk_score"], nid)
        )
        ordered_ids.extend(comp_sorted)
        for nxt in sorted(scc_adj.get(sid, set())):
            scc_in_deg[nxt] -= 1
            if scc_in_deg[nxt] == 0:
                min_stage = min(by_id[nid]["stage"] for nid in sccs[nxt])
                max_risk = max(by_id[nid]["risk_score"] for nid in sccs[nxt])
                heapq.heappush(heap, (min_stage, -max_risk, nxt))

    pos_map = {nid: idx + 1 for idx, nid in enumerate(ordered_ids)}
    result: list[dict[str, Any]] = []
    session_num = 1
    session_min = 0.0
    session_loc = 0

    for nid in ordered_ids:
        item = dict(by_id[nid])
        badges: list[str] = []
        if item.get("is_root_contract"):
            badges.append("ROOT CONTRACT")
        if nid in cycle_nodes:
            badges.append("CYCLE (SCC)")
        for dep in item.get("depends_on", []):
            if dep in pos_map:
                badges.append(f"DEPENDS ON #{pos_map[dep]}")
        if item.get("unblocks"):
            badges.append(f"UNBLOCKS {len(item['unblocks'])}")
        if item.get("missing_cochange"):
            badges.append("CO-CHANGE MISSING")
        if item.get("self_review_violation"):
            badges.append("SELF-REVIEW BLOCKED")
        elif item.get("ai_review_passed"):
            badges.append("AI APPROVED")
        else:
            badges.append("AWAITING AI REVIEW")
        item["badges"] = badges

        est_min = float(item["estimated_minutes"])
        loc = int(item.get("loc_changed", 30))
        if session_min > 0 and (session_min + est_min > MAX_SESSION_MIN or session_loc + loc > MAX_SESSION_LOC):
            session_num += 1
            session_min = 0.0
            session_loc = 0
        session_min += est_min
        session_loc += loc
        item["session_number"] = session_num
        item["session_minutes"] = round(MAX_SESSION_MIN)
        result.append(item)

    return result


def build_bundle(blueprint: dict[str, Any], bridge_endpoint: str | None = None) -> dict[str, Any]:
    project = blueprint.get("project", "project")
    slice_id = blueprint.get("slice_id", "S1")
    tier_rank_map = {"L1": 1, "L2": 2, "L3": 3, "L4": 4, "L5": 5}

    enriched: list[dict[str, Any]] = []
    for raw in blueprint.get("constructs", []):
        node_id = raw["slot_id"]
        tier = raw.get("tier", "L5")
        risk = compute_composite_risk(raw)
        est_min = estimate_review_minutes(raw, risk)
        stage = classify_stage(raw)

        meta_for_pr = {
            "project": project,
            "slice_id": slice_id,
            "module_id": raw.get("module_id"),
            "story_id": raw.get("story_id"),
            "unit_id": raw.get("unit_id"),
            "construct_kind": raw.get("construct_kind", "fn"),
            "symbol": raw.get("symbol", node_id),
            "tier": tier,
            "language": raw.get("language", "polyglot"),
            "scope": raw.get("scope", "core"),
            "summary": raw.get("summary", raw.get("behavior", {}).get("responsibility", f"implement {node_id}")),
            "epoch": int(raw.get("epoch", 1)),
        }

        lineage_parts = [
            project,
            slice_id,
            raw.get("module_id"),
            raw.get("story_id"),
            raw.get("unit_id"),
            f"{raw.get('construct_kind', 'fn')}:{raw.get('symbol', node_id)}",
        ]
        gates = raw.get("gates", {"G0": {"passed": True, "summary": "Build & lint clean"}})
        gates_passed = all(g.get("passed", False) for g in gates.values()) if gates else True
        ai_rev = raw.get("ai_review", {})
        impl_id = str(ai_rev.get("implementer_agent_id", "")).strip()
        rev_id = str(ai_rev.get("reviewer_agent_id", "")).strip()
        verdict = str(ai_rev.get("verdict", "PENDING")).upper()
        self_review_violation = bool(impl_id and rev_id and impl_id == rev_id)
        ai_review_passed = (verdict == "APPROVED") and bool(rev_id) and not self_review_violation

        enriched.append(
            {
                "node_id": node_id,
                "review_task_id": raw.get("review_task_id", f"{node_id}::review"),
                "title": f"{raw.get('construct_kind', 'fn')}:{raw.get('symbol', node_id)}",
                "tier": tier,
                "tier_rank": tier_rank_map.get(tier, 5),
                "language": raw.get("language", "polyglot"),
                "construct_kind": raw.get("construct_kind", "fn"),
                "dmn_construct_rule": raw.get("dmn_construct_rule", "DMN-C01"),
                "file_path": raw.get("file_path", ""),
                "signature": raw.get("signature", ""),
                "branch": raw.get("branch", f"feat/{slice_id.lower()}-{node_id}"),
                "parent_branch": raw.get("parent_branch", f"feat/{slice_id.lower()}-{raw.get('unit_id', 'u1').lower()}"),
                "head_sha": raw.get("head_sha", "00000000"),
                "epoch": int(raw.get("epoch", 1)),
                "lineage_breadcrumb": " -> ".join(p for p in lineage_parts if p),
                "behavior": raw.get("behavior", {"responsibility": meta_for_pr["summary"], "operations": []}),
                "traceability": raw.get("traceability", {}),
                "depends_on": raw.get("depends_on", []),
                "unblocks": raw.get("unblocks", []),
                "unmerged_children": raw.get("unmerged_children", []),
                "is_root_contract": bool(raw.get("is_root_contract", False)),
                "missing_cochange": bool(raw.get("missing_cochange", False)),
                "loc_changed": int(raw.get("loc_changed", 35)),
                "stage": stage,
                "stage_label": STAGE_LABELS[stage],
                "risk_score": risk,
                "estimated_minutes": est_min,
                "diff": raw.get("diff", ""),
                "gates": gates,
                "gates_passed": gates_passed,
                "ai_review": {
                    "implementer_agent_id": impl_id,
                    "reviewer_agent_id": rev_id,
                    "verdict": verdict,
                    "cycles_completed": int(ai_rev.get("cycles_completed", 1)),
                    "summary": str(ai_rev.get("summary", "")),
                },
                "self_review_violation": self_review_violation,
                "ai_review_passed": ai_review_passed,
                "pr_title": render_pr_body.render_pr_title(meta_for_pr),
                "pr_labels": render_pr_body.render_pr_labels(meta_for_pr),
            }
        )

    roadmap = order_roadmap(enriched)
    return {
        "schema_version": "2.1.0",
        "generated_by": "scripts/build_review_site.py (zero-AI)",
        "project": project,
        "slice_id": slice_id,
        "bridge_endpoint": bridge_endpoint,
        "total_nodes": len(roadmap),
        "total_estimated_minutes": round(sum(i["estimated_minutes"] for i in roadmap), 1),
        "roadmap": roadmap,
    }


def compile_site(
    blueprint_path: Path,
    template_dir: Path,
    out_dir: Path,
    bridge_endpoint: str | None = None,
) -> dict[str, Any]:
    blueprint = json.loads(blueprint_path.read_text(encoding="utf-8"))
    bundle = build_bundle(blueprint, bridge_endpoint=bridge_endpoint)

    out_dir.mkdir(parents=True, exist_ok=True)
    for asset in ("index.html", "styles.css", "app.js"):
        src = template_dir / asset
        if not src.exists():
            raise FileNotFoundError(f"Missing static portal template asset: {src}")
        shutil.copy2(src, out_dir / asset)

    (out_dir / "blueprint-bundle.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return bundle


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-AI Blueprint Review Portal Compiler")
    parser.add_argument("--blueprint", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument(
        "--template-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "templates" / "blueprint-review-portal",
    )
    parser.add_argument("--bridge-endpoint", type=str, default=None)
    args = parser.parse_args()

    bundle = compile_site(args.blueprint, args.template_dir, args.out_dir, args.bridge_endpoint)
    print(
        json.dumps(
            {
                "compiled": True,
                "out_dir": str(args.out_dir),
                "total_nodes": bundle["total_nodes"],
                "total_estimated_minutes": bundle["total_estimated_minutes"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
