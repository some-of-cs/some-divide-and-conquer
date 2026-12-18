---
name: blueprint-review-portal
description: Zero-AI template-compiled Interactive Blueprint Review Website with 6-stage Guided Human Review Roadmap, Tarjan SCC + Composite Risk ordering, and Approve-to-Merge-Up / Reject-to-Patch-Inject controls. Never generates website code via AI.
---
# Zero-AI Interactive Blueprint Review Portal (`blueprint-review-portal`)

Compile any 6-level polyglot blueprint, gate scorecard, and Task DAG into a reusable static review web app without ever invoking an LLM to write HTML/CSS/JS.

## Steps

1. **Compile Static Review Site (Zero-AI)**:
   - Run `python3 scripts/build_review_site.py --blueprint <blueprint.json> --out-dir <out_dir>`.
   - This computes Tarjan SCCs, 0-100 Composite Risk Scores, 6-stage Guided Review ordering, and Auto-Session Splits (55 min / 400 eLOC), writes `blueprint-bundle.json`, and copies `templates/blueprint-review-portal/*`.

2. **Review & Decide in Portal**:
   - Open `<out_dir>/index.html` locally (private repos stay strictly local; never expose private repos on public GitHub Pages).
   - Use `j`/`k` to step through the numbered roadmap, `a` to **Approve & Merge Up** (L5 -> L4 -> L3 -> L2 -> L1 -> `main`), and `r` to **Reject & Dispatch Patch** (Targeted Patch or Clean Slot Regeneration).

3. **Drain Decisions Deterministically**:
   - Export `decisions-queue.jsonl` (or post to a local bridge) and execute `python3 scripts/process_review_decisions.py --decisions .agents/reviews/decisions-queue.jsonl --graph .agents/dag/task-graph.json [--execute-git]`.
   - Approved nodes merge upward only when `head_sha` matches and all gates/children are green; rejected nodes atomically inject an epoch-indexed `(patch -> re-review)` pair into `task-graph.json`.
