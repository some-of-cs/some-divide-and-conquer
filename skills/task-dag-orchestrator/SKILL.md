---
name: task-dag-orchestrator
description: Phase 1.75 Hybrid C GPU-Grid Blueprint Materializer & Polyglot Skeleton Verification, Phase 1.8 Pre-Compiled Non-Blocking Task DAG, Native Rust Task Queue Daemon (dac-queue-d) with zero data races, single-writer shared-slot patching, Kleppmann fencing tokens, hard anti-self-review enforcement (HTTP 403), and Multi-Sign-Off Task Templates (Implementer, 1..N Reviewers, 0..M Patchers/Batchers).
---
# Pre-Compiled Task DAG, Hybrid C GPU Grid & Native Rust Queue (`task-dag-orchestrator`)

Eliminate wave barriers, concurrent write collisions, and self-review violations by pre-allocating every file/slot up front ("GPU grid") and coordinating all subagents through the native Rust Task Queue daemon (`dac-queue-d`).

## Steps

1. **Phase 1.75 Hybrid C GPU-Grid Materialization (Zero-AI)**:
   - Run `python3 scripts/materialize_blueprint.py --blueprint <blueprint.json> --repo-root .`.
   - `dedicated_file` (default): Pre-creates one dedicated construct file per task plus auto-generated barrel re-exports (`mod.rs`, `index.ts`, `__init__.py`).
   - `shared_slot` (mandatory shared files only): Pre-creates `@slot:begin..@slot:end` sentinel regions written exclusively by `dac-queue-d`'s single-writer endpoint.
   - Emits per-task Multi-Sign-Off cards in `.agents/tasks/<task_id>.md` and `.agents/dag/lane-manifest.json`.
   - Verify compiling typed holes via `python3 scripts/quality/skeleton_verifier.py --repo-root . --contracts-dir docs/user-stories --run-compile`.

2. **Start Native Rust Task Queue Daemon (`dac-queue-d`) & Seed Tasks**:
   - Launch `crates/dac-queue-d` (SQLite WAL + `BEGIN IMMEDIATE` + per-file `Mutex` atomic swap) and seed `.agents/dag/lane-manifest.json` via `POST /tasks/seed`.

3. **Zero-Race Subagent Execution & Multi-Sign-Off Lifecycle**:
   - `POST /tasks/claim`: Atomic claim with `fencing_token` and `lease_ttl`.
   - `POST /tasks/{id}/write-slot`: Single-writer atomic slot update for `shared_slot` files.
   - `POST /tasks/{id}/submit`: Appends SHA-256 `implementer` or `patcher` sign-off and moves `IN_PROGRESS -> IN_REVIEW`.
   - `POST /tasks/{id}/review`: Hard-blocks self-review (`HTTP 403 SELF_REVIEW_FORBIDDEN`), supports `1..N` independent reviewers (`required_reviewers` quorum), and `0..M` patchers across epochs `#e2..#eN`.
