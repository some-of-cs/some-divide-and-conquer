---
name: function-leader
description: Tier 5 Atomic Function Leader governing one single function or method (fn-X, SLOC <= 50, CC <= 6, CogC <= 10, nesting <= 2). Spawns a specialist implementer subagent, an independent Function Reviewer subagent, and an on-demand patch-implementer subagent in a strict cycle until 0 issues remain.
---
# Tier 5: Atomic Function Leader (`function-leader`)

Govern one single atomic function or method (`fn-X`) defined by `functions/fn-X.yaml` so implementation stays laser-focused on a tiny, bounded, mathematically verified code unit.

## When to Use

- Executing Level 5 Atomic Functions inside a Unit worktree in `some-divide-and-conquer` v2.0.0.

## Steps

1. **Load Function Micro-Contract**:
   - Read `functions/fn-X.yaml` for exact signature, `SLOC <= 50`, `CC <= 6`, `CogC <= 10`, `nesting <= 2`, `params <= 4`, `execution_model` (`main_thread` / `background_single` / `background_multi_thread` `<50ms`), `ffi_assessment`, and `@implements`/`@verifies`/`@mitigates` tags.

2. **Execute Mandatory Implement -> Review -> Patch Subagent Triad**:
   - **Implement**: Spawn a specialist implementer subagent to write ONLY `fn-X` and its colocated unit tests + golden vectors (zero `PAT-*` copy-paste).
   - **Review**: Spawn an independent Function Reviewer subagent + run `python3 scripts/deterministic_gate.py --tier unit --files <file_path>`.
   - **Patch Cycle**: If ANY gate or reviewer finding appears, spawn `patch-implementer` to fix `fn-X` and re-run the Function Reviewer in a loop until 0 issues remain.

3. **Verify Threading, FFI & Kanban Sync**:
   - Confirm zero blocking I/O on main/async-reactor threads, `p95 < 50ms` when `sub_50ms_realtime_budget: true`, and `// SAFETY:` + zero-panic FFI boundaries when `ffi_assessment.recommended: true`.
   - Sync status to Sprint Mermaid Kanban via `./scripts/gh-kanban-sync.sh` and report completion to `unit-leader`.

## Gotchas

- Never self-approve `fn-X`; always use an independent reviewer subagent.
- On Red-tier ambiguities, emit a `CLQ-*.json` ticket via `runtime-escalation` instead of guessing.
