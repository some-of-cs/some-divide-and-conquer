---
name: task-dag-orchestrator
description: Phase 1.75 Hybrid C GPU-Grid Blueprint Materializer with Per-Task Context Mind Map & Validation Layers, Native Rust Task Queue Daemon (dac-queue-d) with Anti-Sybil One-Time Agent Signup (agent-1..N, model/effort, single-use tickets, no re-signup), single-writer shared-slot patching, Kleppmann fencing tokens, hard anti-self-review enforcement (HTTP 403), and Multi-Sign-Off Task Templates (Implementer, 1..N Reviewers, 0..M Patchers/Batchers).
---
# Pre-Compiled Task DAG, Hybrid C GPU Grid & Anti-Sybil Rust Queue (`task-dag-orchestrator`)

Eliminate wave barriers, concurrent write collisions, and Sybil/self-review spoofing by pre-allocating every file/slot up front ("GPU grid") and coordinating all subagents through the native Rust Task Queue daemon (`dac-queue-d`).

## Steps

1. **Phase 1.75 Hybrid C GPU-Grid Materialization (Zero-AI)**:
   - Run `python3 scripts/materialize_blueprint.py --blueprint <blueprint.json> --repo-root .`.
   - Pre-creates every `dedicated_file` + barrel (`mod.rs`/`index.ts`/`__init__.py`) and `shared_slot` sentinel markers (`@slot:begin..@slot:end`).
   - Emits `.agents/tasks/<task_id>.md` containing:
     - **Per-Task Context Mind Map** (`flowchart LR` showing Upstream `uses_from` -> Current -> Downstream `used_by` tasks).
     - **5-Layer Validation Matrix (`L1–L5`) & Critical Scenarios Table** (`happy`, `edge`, `negative`, `security` + golden vectors).
     - **Multi-Role Sign-Off Ledger** (Implementer, `1..N` Independent Reviewers, `0..M` Patchers/Batchers, Human Portal) with `Agent ID`, `Model / Effort`, and SHA-256 `Signature Hash`.

2. **Anti-Sybil One-Time Agent Signup (`dac-queue-d`)**:
   - Orchestrator (holding `DAC_ADMIN_SECRET`) calls `POST /admin/mint-ticket` (`assigned_role: "implementer" | "reviewer" | "patcher"`) per spawned subagent.
   - Subagent calls `POST /agents/signup` **strictly once** with `{ ticket_id, runtime_fingerprint, model_name, effort_level }` and receives sequential `agent-1`, `agent-2`, ... + `session_token`.
   - **Zero Logout / Zero Re-Signup**: `ticket_id` and `runtime_fingerprint` are permanently `UNIQUE`; duplicate signups return `HTTP 409 AGENT_ALREADY_REGISTERED`.

3. **Zero-Race Subagent Execution & Programmatic Anti-Self-Review**:
   - `POST /tasks/claim` (`{ session_token }`): Role-locked atomic claim with `fencing_token` and `lease_ttl`.
   - `POST /tasks/{id}/write-slot`: Single-writer atomic slot update for `shared_slot` files.
   - `POST /tasks/{id}/submit`: Records `agent-N` + `model_name` + `effort_level` sign-off and moves `IN_PROGRESS -> IN_REVIEW`.
   - `POST /tasks/{id}/review`: Hard-blocks non-reviewers (`403 ROLE_MISMATCH`) and self-reviewers (`403 SELF_REVIEW_FORBIDDEN`), enforces `required_reviewers` quorum (`1..N`), and dispatches epoch-indexed patchers (`0..M`).
