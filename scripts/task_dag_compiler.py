#!/usr/bin/env python3
"""Phase 1.8 Pre-Compiled Task DAG Compiler & Dynamic Patch Injector (Zero-AI).

Compiles 6-level polyglot blueprint contracts into a non-blocking task DAG
(`.agents/dag/task-graph.json`) with:
  - Polyglot Interface Pipelining (`u_sig` signature nodes unblocking consumers early)
  - PEFT Optimistic Cost Table (OCT) + INSPIRIT fanout-boosted priority scoring
  - Zero wave barriers (Kahn `in_degree` unblocking)
  - Epoch-indexed `(task_id, epoch)` atomic edge-splitting for dynamic patch injection
  - Bounded `R_max` recursion guard & `SUSPENDED_CLQ` zero-slot yielding
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

DEFAULT_R_MAX = 5
HIGH_FANOUT_THRESHOLD = 2


def _action_key(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _compute_peft_oct(nodes: dict[str, dict[str, Any]], children: dict[str, list[str]]) -> dict[str, float]:
    """Compute Optimistic Cost Table (critical path length from node to sink)."""
    in_deg = {nid: 0 for nid in nodes}
    for parent, ch_list in children.items():
        for ch in ch_list:
            if ch in in_deg:
                in_deg[ch] += 1

    q = deque(sorted(nid for nid, deg in in_deg.items() if deg == 0))
    topo: list[str] = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in children.get(u, []):
            if v in in_deg:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    q.append(v)

    if len(topo) != len(nodes):
        raise ValueError("Cycle detected in compiled Task DAG; DAG must remain strictly acyclic.")

    oct_val: dict[str, float] = {}
    for nid in reversed(topo):
        cost = float(nodes[nid].get("estimated_cost_min", 5.0))
        ch_list = [c for c in children.get(nid, []) if c in oct_val]
        oct_val[nid] = cost + (max(oct_val[c] for c in ch_list) if ch_list else 0.0)
    return oct_val


def _refresh_graph_metrics(graph: dict[str, Any]) -> dict[str, Any]:
    nodes: dict[str, dict[str, Any]] = graph["nodes"]
    edges: list[dict[str, str]] = graph["edges"]

    children: dict[str, list[str]] = defaultdict(list)
    parents: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        src, dst = e["from"], e["to"]
        if src in nodes and dst in nodes:
            children[src].append(dst)
            parents[dst].append(src)

    oct_scores = _compute_peft_oct(nodes, children)

    for nid, node in nodes.items():
        unresolved = sum(
            1 for p in parents.get(nid, []) if nodes[p].get("status") not in ("COMPLETED", "MERGED", "REJECTED")
        )
        node["in_degree"] = unresolved
        node["fanout"] = len(children.get(nid, []))
        node["peft_oct"] = round(oct_scores[nid], 2)
        node["priority_score"] = round(oct_scores[nid] + (3.0 * node["fanout"]), 2)
        if node.get("status") == "PENDING" and unresolved == 0:
            node["status"] = "READY"
        elif node.get("status") == "READY" and unresolved > 0:
            node["status"] = "PENDING"

    graph["summary"] = {
        "total_tasks": len(nodes),
        "total_edges": len(edges),
        "ready_tasks": sum(1 for n in nodes.values() if n["status"] == "READY"),
        "completed_tasks": sum(1 for n in nodes.values() if n["status"] in ("COMPLETED", "MERGED")),
        "suspended_clq": sum(1 for n in nodes.values() if n["status"] == "SUSPENDED_CLQ"),
    }
    return graph


def compile_blueprint(blueprint: dict[str, Any]) -> dict[str, Any]:
    """Compile a 6-level polyglot blueprint JSON into a pre-compiled Task DAG."""
    project = blueprint.get("project", "project")
    slice_id = blueprint.get("slice_id", "S1")
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, str]] = []

    constructs = blueprint.get("constructs", [])
    fanout_counts: dict[str, int] = defaultdict(int)
    for c in constructs:
        for dep in c.get("depends_on", []):
            fanout_counts[dep] += 1

    unit_slots: dict[str, list[str]] = defaultdict(list)
    story_units: dict[str, set[str]] = defaultdict(set)
    module_stories: dict[str, set[str]] = defaultdict(set)
    modules_seen: set[str] = set()

    sig_node_for_slot: dict[str, str] = {}

    for c in constructs:
        sid = c["slot_id"]
        lang = c.get("language", "rust")
        kind = c.get("construct_kind", "fn")
        unit_id = c["unit_id"]
        story_id = c["story_id"]
        module_id = c["module_id"]
        is_root = bool(c.get("is_root_contract", False))
        est_min = float(c.get("estimated_cost_min", 6.0))

        unit_slots[unit_id].append(sid)
        story_units[story_id].add(unit_id)
        module_stories[module_id].add(story_id)
        modules_seen.add(module_id)

        impl_id = f"{sid}::impl"
        rev_id = f"{sid}::review"

        if is_root or fanout_counts[sid] >= HIGH_FANOUT_THRESHOLD:
            sig_id = f"{sid}::sig"
            sig_node_for_slot[sid] = sig_id
            nodes[sig_id] = {
                "task_id": sig_id,
                "slot_id": sid,
                "tier": "L5",
                "role": "construct-signature",
                "language": lang,
                "construct_kind": kind,
                "lineage": {
                    "project": project,
                    "slice_id": slice_id,
                    "module_id": module_id,
                    "story_id": story_id,
                    "unit_id": unit_id,
                },
                "branch": c.get("branch", f"feat/{slice_id.lower()}-{unit_id.lower()}-{sid}"),
                "parent_branch": c.get("parent_branch", f"feat/{slice_id.lower()}-{unit_id.lower()}"),
                "epoch": 1,
                "r_max": DEFAULT_R_MAX,
                "estimated_cost_min": 2.0,
                "status": "PENDING",
                "action_key": _action_key({"task": sig_id, "sig": c.get("signature", "")}),
            }
            edges.append({"from": sig_id, "to": impl_id, "kind": "interface_pipeline"})

        nodes[impl_id] = {
            "task_id": impl_id,
            "slot_id": sid,
            "tier": "L5",
            "role": "construct-implement",
            "language": lang,
            "construct_kind": kind,
            "file_path": c.get("file_path", ""),
            "symbol": c.get("symbol", sid),
            "lineage": {
                "project": project,
                "slice_id": slice_id,
                "module_id": module_id,
                "story_id": story_id,
                "unit_id": unit_id,
            },
            "branch": c.get("branch", f"feat/{slice_id.lower()}-{unit_id.lower()}-{sid}"),
            "parent_branch": c.get("parent_branch", f"feat/{slice_id.lower()}-{unit_id.lower()}"),
            "epoch": 1,
            "r_max": DEFAULT_R_MAX,
            "estimated_cost_min": est_min,
            "status": "PENDING",
            "action_key": _action_key({"task": impl_id, "sig": c.get("signature", ""), "file": c.get("file_path", "")}),
        }

        nodes[rev_id] = {
            "task_id": rev_id,
            "slot_id": sid,
            "tier": "L5",
            "role": "construct-review",
            "language": lang,
            "construct_kind": kind,
            "lineage": nodes[impl_id]["lineage"],
            "branch": nodes[impl_id]["branch"],
            "parent_branch": nodes[impl_id]["parent_branch"],
            "epoch": 1,
            "r_max": DEFAULT_R_MAX,
            "estimated_cost_min": 3.0,
            "status": "PENDING",
            "action_key": _action_key({"task": rev_id, "parent": impl_id}),
        }
        edges.append({"from": impl_id, "to": rev_id, "kind": "review_gate"})

    for c in constructs:
        sid = c["slot_id"]
        target_start = sig_node_for_slot.get(sid, f"{sid}::impl")
        for dep in c.get("depends_on", []):
            upstream = sig_node_for_slot.get(dep, f"{dep}::review")
            if upstream in nodes and target_start in nodes:
                edges.append({"from": upstream, "to": target_start, "kind": "dependency"})

    for unit_id, slots in sorted(unit_slots.items()):
        u_rev = f"{unit_id}::unit-review"
        nodes[u_rev] = {
            "task_id": u_rev,
            "tier": "L4",
            "role": "unit-review",
            "unit_id": unit_id,
            "epoch": 1,
            "r_max": DEFAULT_R_MAX,
            "estimated_cost_min": 4.0,
            "status": "PENDING",
            "action_key": _action_key({"task": u_rev, "slots": sorted(slots)}),
        }
        for sid in slots:
            edges.append({"from": f"{sid}::review", "to": u_rev, "kind": "promote_up"})

    for story_id, units in sorted(story_units.items()):
        s_rev = f"{story_id}::story-review"
        nodes[s_rev] = {
            "task_id": s_rev,
            "tier": "L3",
            "role": "story-review",
            "story_id": story_id,
            "epoch": 1,
            "r_max": DEFAULT_R_MAX,
            "estimated_cost_min": 5.0,
            "status": "PENDING",
            "action_key": _action_key({"task": s_rev, "units": sorted(units)}),
        }
        for uid in sorted(units):
            edges.append({"from": f"{uid}::unit-review", "to": s_rev, "kind": "promote_up"})

    for module_id, stories in sorted(module_stories.items()):
        m_rev = f"{module_id}::module-review"
        nodes[m_rev] = {
            "task_id": m_rev,
            "tier": "L2",
            "role": "module-review",
            "module_id": module_id,
            "epoch": 1,
            "r_max": DEFAULT_R_MAX,
            "estimated_cost_min": 6.0,
            "status": "PENDING",
            "action_key": _action_key({"task": m_rev, "stories": sorted(stories)}),
        }
        for st_id in sorted(stories):
            edges.append({"from": f"{st_id}::story-review", "to": m_rev, "kind": "promote_up"})

    slice_rev = f"{slice_id}::slice-review"
    nodes[slice_rev] = {
        "task_id": slice_rev,
        "tier": "L1",
        "role": "slice-review",
        "slice_id": slice_id,
        "epoch": 1,
        "r_max": DEFAULT_R_MAX,
        "estimated_cost_min": 8.0,
        "status": "PENDING",
        "action_key": _action_key({"task": slice_rev, "modules": sorted(modules_seen)}),
    }
    for mid in sorted(modules_seen):
        edges.append({"from": f"{mid}::module-review", "to": slice_rev, "kind": "promote_up"})

    graph = {
        "schema_version": "2.1.0",
        "project": project,
        "slice_id": slice_id,
        "nodes": nodes,
        "edges": edges,
        "patch_wal": [],
    }
    return _refresh_graph_metrics(graph)


def expand_patch(
    graph: dict[str, Any],
    target_review_task: str,
    reason: str,
    mode: str = "patch",
) -> dict[str, Any]:
    """Epoch-indexed atomic edge-splitting: inject (patch -> re-review) without blocking siblings."""
    nodes = graph["nodes"]
    edges = graph["edges"]
    if target_review_task not in nodes:
        raise KeyError(f"Unknown task_id: {target_review_task}")

    old_node = nodes[target_review_task]
    next_epoch = int(old_node.get("epoch", 1)) + 1
    r_max = int(old_node.get("r_max", DEFAULT_R_MAX))
    if next_epoch > r_max:
        raise RuntimeError(
            f"Recursion cap R_max ({r_max}) exceeded for {target_review_task}; escalate via CLQ."
        )

    base_id = target_review_task.split("#e")[0]
    patch_id = f"{base_id}::patch#e{next_epoch}"
    rereview_id = f"{base_id}#e{next_epoch}"

    old_node["status"] = "REJECTED"

    nodes[patch_id] = {
        "task_id": patch_id,
        "slot_id": old_node.get("slot_id"),
        "tier": old_node["tier"],
        "role": "patch-implementer" if mode == "patch" else "clean-regenerate",
        "language": old_node.get("language", "polyglot"),
        "lineage": old_node.get("lineage", {}),
        "branch": old_node.get("branch", ""),
        "parent_branch": old_node.get("parent_branch", ""),
        "epoch": next_epoch,
        "r_max": r_max,
        "rejection_reason": reason,
        "estimated_cost_min": 4.0,
        "status": "READY",
        "action_key": _action_key({"task": patch_id, "reason": reason, "epoch": next_epoch}),
    }

    nodes[rereview_id] = {
        **old_node,
        "task_id": rereview_id,
        "epoch": next_epoch,
        "status": "PENDING",
        "action_key": _action_key({"task": rereview_id, "patch": patch_id}),
    }

    rewired = 0
    for e in edges:
        if e["from"] == target_review_task:
            e["from"] = rereview_id
            rewired += 1

    edges.append({"from": target_review_task, "to": patch_id, "kind": "rejection_spawn"})
    edges.append({"from": patch_id, "to": rereview_id, "kind": "review_gate"})

    graph.setdefault("patch_wal", []).append(
        {
            "rejected_task": target_review_task,
            "patch_task": patch_id,
            "rereview_task": rereview_id,
            "epoch": next_epoch,
            "mode": mode,
            "reason": reason,
            "rewired_downstream_edges": rewired,
        }
    )
    return _refresh_graph_metrics(graph)


def diff_graphs(old_graph: dict[str, Any], new_graph: dict[str, Any]) -> dict[str, Any]:
    old_nodes = old_graph.get("nodes", {})
    new_nodes = new_graph.get("nodes", {})
    added = sorted(set(new_nodes) - set(old_nodes))
    removed = sorted(set(old_nodes) - set(new_nodes))
    changed = sorted(
        nid
        for nid in set(old_nodes) & set(new_nodes)
        if old_nodes[nid].get("action_key") != new_nodes[nid].get("action_key")
    )
    unchanged = sorted(
        nid
        for nid in set(old_nodes) & set(new_nodes)
        if old_nodes[nid].get("action_key") == new_nodes[nid].get("action_key")
    )
    return {"added": added, "removed": removed, "changed": changed, "unchanged_count": len(unchanged)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 1.8 Polyglot Task DAG Compiler")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_comp = sub.add_parser("compile", help="Compile blueprint JSON into task-graph.json")
    p_comp.add_argument("--blueprint", type=Path, required=True)
    p_comp.add_argument("--out", type=Path, required=True)

    p_q = sub.add_parser("query", help="List READY tasks sorted by HF-PEFT-WS priority")
    p_q.add_argument("--graph", type=Path, required=True)
    p_q.add_argument("--tier", type=str, default=None)

    p_diff = sub.add_parser("diff", help="Compare two task-graph.json files by action_key")
    p_diff.add_argument("--old", type=Path, required=True)
    p_diff.add_argument("--new", type=Path, required=True)

    p_patch = sub.add_parser("expand-patch", help="Atomically inject (patch -> re-review) on rejection")
    p_patch.add_argument("--graph", type=Path, required=True)
    p_patch.add_argument("--task-id", type=str, required=True)
    p_patch.add_argument("--reason", type=str, required=True)
    p_patch.add_argument("--mode", choices=["patch", "clean-regen"], default="patch")
    p_patch.add_argument("--out", type=Path, default=None)

    args = parser.parse_args()

    if args.cmd == "compile":
        bp = json.loads(args.blueprint.read_text(encoding="utf-8"))
        dag = compile_blueprint(bp)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(dag, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(dag["summary"], indent=2))
        return 0

    if args.cmd == "query":
        dag = json.loads(args.graph.read_text(encoding="utf-8"))
        ready = [
            n
            for n in dag["nodes"].values()
            if n["status"] == "READY" and (args.tier is None or n["tier"] == args.tier)
        ]
        ready.sort(key=lambda n: (-float(n.get("priority_score", 0.0)), n["task_id"]))
        print(json.dumps(ready, indent=2))
        return 0

    if args.cmd == "diff":
        old_g = json.loads(args.old.read_text(encoding="utf-8"))
        new_g = json.loads(args.new.read_text(encoding="utf-8"))
        print(json.dumps(diff_graphs(old_g, new_g), indent=2))
        return 0

    if args.cmd == "expand-patch":
        dag = json.loads(args.graph.read_text(encoding="utf-8"))
        updated = expand_patch(dag, args.task_id, args.reason, args.mode)
        out_path = args.out or args.graph
        out_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(updated["patch_wal"][-1], indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
