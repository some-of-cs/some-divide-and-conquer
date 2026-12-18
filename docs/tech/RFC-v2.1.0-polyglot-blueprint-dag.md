# RFC v2.1.0: Polyglot Compiling Skeletons, Zero-AI Review Portal, Fractal PR Standard & Non-Blocking Multi-Account Task DAG

- **Status**: Shipped (`v2.1.0`)
- **Scope**: Polyglot (`rust`, `kotlin`, `swift`, `typescript`, `go`, `python`)
- **Explicitly Deferred**: Local LLM specialist worker ("Rust/Language Parrot") is intentionally deferred to `v2.2.0` pending deeper function-level accuracy benchmarking.

## 1. Phase 1.75: Polyglot Compiling Skeleton Pass ("GPU Framebuffer")

Before parallel implementation begins, the orchestrator pre-allocates the 6-level directory structure, module interfaces, and compiling typed-hole markers using `schemas/language-adapters.json`:

| Language | Typed-Hole Marker | Skeleton Verify Command | Interface Pipeline Artifact |
| :--- | :--- | :--- | :--- |
| Rust | `todo!("slot:<id>")` | `cargo check --workspace --all-targets` | `.rmeta` |
| Kotlin | `TODO("slot:<id>")` | `./gradlew compileKotlin compileTestKotlin` | `compile-abi.jar` |
| Swift | `fatalError("slot:<id>")` | `swift build --build-tests` | `.swiftinterface` |
| TypeScript | `throw new Error("slot:<id>");` | `npx tsc --noEmit` | `.d.ts` |
| Go | `panic("slot:<id>")` | `go build ./...` | `exportdata` |
| Python | `raise NotImplementedError("slot:<id>")` | `pyright` | `.pyi` |

`scripts/quality/skeleton_verifier.py` enforces 1:1 bijection between `schemas/construct.contract.yaml` slots and typed holes in source files, disjoint unit file ownership, and macro justification (`why_generics_insufficient`).

## 2. Polyglot Construct-Type Taxonomy (`DMN-C01..C13`) & Tier-5 `construct-leader`

Tier 5 generalizes from function-only (`fn-X`) to **all atomic language constructs** (`fn`, `struct`, `enum`, `trait`, `sealed`, `protocol`, `class`, `macro`, `const`, `type`) governed by `skills/construct-leader/SKILL.md` and `agents/construct-leader.md`.

## 3. Zero-AI Template-Compiled Interactive Blueprint Review Portal & Guided Roadmap

- **Strict Zero-AI Website Rule**: `templates/blueprint-review-portal/` (`index.html`, `styles.css`, `app.js`) is a single reusable static SPA template. `scripts/build_review_site.py` deterministically compiles blueprint metadata, diffs, gate reports, and Task DAG into `blueprint-bundle.json` and copies the template—zero AI code is generated per project.
- **Two-Stage Gate (Independent AI Review Loop -> Final Human Approval & Merge Up)**: Every construct, unit, story, module, and slice MUST complete an automated **Implement -> Independent AI Review -> Patch** loop until an **independent reviewer subagent** (`reviewer_agent_id != implementer_agent_id`, never self-judging) issues `APPROVED` with 0 issues. Only then does the portal unlock your final **Approve & Merge Up** (`a`) button.
- **Guided Human Review Roadmap**: 6-stage walkthrough (`0 Macro Brief` -> `1 Root Contracts` -> `2 Risk-Weighted Core` -> `3 Cross-Boundary Wiring` -> `4 Tests` -> `5 Mechanical/Generated`), ordered via Tarjan SCC condensation + Max-Heap Kahn topological sort using the 0–100 Composite Risk Score (`25% CogC + 25% JIT Churn + 20% Blast Radius + 20% Security + 10% Social`), with Auto-Session Splits every 55 min / 400 eLOC.
- **Approve & Merge Up / Reject & Dispatch Patch**: Clicking **Approve** (`a`) merges the reviewed node into its parent tier (`L5 -> L4 -> L3 -> L2 -> L1 -> main`) with independent-AI-approval verification, stale-SHA protection, gate-lock, and child-complete invariant checks via `scripts/process_review_decisions.py`. Clicking **Reject** (`r`) writes structured feedback to `.agents/reviews/human-review-feedback.json` and atomically injects an epoch-indexed `(patch -> re-review)` pair into `task-graph.json`.

## 4. Standardized Fractal GitHub PR Naming & 7-Section Auto-Rendered Body

Enforced deterministically by `scripts/render_pr_body.py`:
- **Title**: `[<project>/S<n>(/M<n>(/US<n>(/U<n>(/<kind>:<symbol>))))(#e<epoch>)] <type>(<scope>): <summary>`
- **Body**: Auto-renders (1) Fractal Lineage & Promotion Path, (2) Detailed Behavior ("What This Does"), (3) Design & Spec Traceability, (4) Dependencies & Owned Files, (5) Deterministic Gate Scorecard, (6) Human Review Guide, and (7) Rejection & Regeneration History.

## 5. Phase 1.8 Pre-Compiled Task DAG & Multi-Account Lease Queue

- `scripts/task_dag_compiler.py` compiles all tiers into `.agents/dag/task-graph.json` with Interface Pipelining (`::sig` + `::impl`), PEFT OCT + INSPIRIT fanout-boosted priority, and epoch-indexed `expand-patch` edge-splitting (`R_max` bounded).
- `scripts/multi_account_queue.py` runs a Two-Plane SQLite WAL lease queue with Kleppmann monotonic fencing tokens, `effect_ledger` idempotency, and `yield` zero-loss quota handoff (`COOLDOWN` + WIP ref) so multiple Gemini accounts pull ready tasks concurrently with zero collisions.
