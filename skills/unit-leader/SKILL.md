---
name: unit-leader
description: Tier 4 Implementation Unit Leader owning one disjoint file/submodule worktree. Spawns function-leader subagents for fn-1..F, enforces disjoint file ownership and PAT-* reuse, runs deterministic unit gates, and drives the Unit Reviewing Council -> patch-implementer cycle until 0 issues remain.
---
# Tier 4: Implementation Unit Leader (`unit-leader`)

Own one disjoint file/submodule worktree (`feat/us-P.M.S.0/unit-i-<scope>`) defined by `units/unit-i.yaml`, coordinating `function-leader` subagents and enforcing zero self-approval.

## When to Use

- Executing Level 4 Implementation Units inside a User Story in `some-divide-and-conquer` v2.0.0.

## Steps

1. **Initialize Unit Worktree & Kanban**:
   - Read `units/unit-i.yaml`, verify `disjoint_owned_files` and `shared_patterns_required` (`PAT-*`), and mark `In Progress` via `./scripts/gh-kanban-sync.sh`.

2. **Delegate Atomic Functions (`fn-1..F`)**:
   - Spawn a `function-leader` subagent for every atomic function `fn-1..F` listed in `unit-i.yaml` (never write production code directly).

3. **Run Unit Deterministic Gates & Review-Patch Triad**:
   - Execute `python3 scripts/deterministic_gate.py --tier unit --base-ref feat/us-P.M.S.0-<slug> --out-json gate-report.json --out-sarif results.sarif`.
   - Open the Unit PR, post the report via `./scripts/post-pr-report.sh --gate-report gate-report.json`, and invoke an independent **Unit Reviewing Council**.
   - If ANY issue is flagged, spawn `patch-implementer` (`patch/us-P.M.S.0-unit-i-*`) and re-run the Unit Reviewing Council in a loop until 0 issues remain (`GATE G-REVIEW APPROVED`).
   - Update Sprint Mermaid Kanban to `Merged` once promoted.

## Gotchas

- Touching any file outside `disjoint_owned_files` fails Gate G-Conform.
- Never duplicate a `PAT-*` pattern from `SHARED_PATTERNS.md`.
