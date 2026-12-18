---
name: task-dag-orchestrator
description: Phase 1.75 Polyglot Skeleton Verification, Phase 1.8 Pre-Compiled Non-Blocking Task DAG (HF-PEFT-WS + Interface Pipelining), Epoch-Indexed Dynamic Patch Injection, and Multi-Account SQLite WAL Lease Queue with Kleppmann fencing tokens and zero-loss quota handoff.
---
# Pre-Compiled Task DAG & Multi-Account Queue (`task-dag-orchestrator`)

Eliminate wave barriers and multi-account collisions by pre-compiling all predictable tasks across all tiers into `.agents/dag/task-graph.json` and coordinating concurrent Gemini accounts via a SQLite WAL lease queue.

## Steps

1. **Phase 1.75 Skeleton Verification**:
   - Run `python3 scripts/quality/skeleton_verifier.py --repo-root . --contracts-dir docs/user-stories --run-compile`.

2. **Phase 1.8 Compile Task DAG**:
   - Run `python3 scripts/task_dag_compiler.py compile --blueprint <blueprint.json> --out .agents/dag/task-graph.json`.
   - High-fanout and root contracts automatically split into fast `::sig` (Interface Pipelining) + `::impl` nodes.

3. **Coordinate Multi-Account Concurrent Execution**:
   - Initialize and sync the lease queue: `python3 scripts/multi_account_queue.py sync-dag --graph .agents/dag/task-graph.json`.
   - Each Gemini account claims highest-priority `READY` work via `claim --account <acct>`, sends `heartbeat`, calls `complete` (which unblocks downstream tasks via Kahn `in_degree`), or calls `yield --wip-ref refs/wip/<task>` on quota exhaustion for zero-loss handoff.
   - Never use GitHub Issues/Projects as a live lease or heartbeat store (secondary rate limits: 80/min, 500/hr).

4. **Dynamic Runtime Patch Injection**:
   - On any council or human rejection, call `python3 scripts/task_dag_compiler.py expand-patch --graph .agents/dag/task-graph.json --task-id <id> --reason "<reason>"` and re-run `multi_account_queue.py sync-dag`.
