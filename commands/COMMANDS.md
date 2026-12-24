# Divide-and-Conquer v2.2.2 Pipeline Commands (`/dac:*` & `@dac-*`)

Invoke any stage explicitly with `/dac:<command>` or `@dac-<command>` (optionally followed by a target repo, slice, or task ID).

| Order | Slash Command | `@` Alias | Target Phase, Skill & Script |
| :--- | :--- | :--- | :--- |
| **Control** | `/dac:status` | `@dac-status` | **Universal Zero-AI Status** (`scripts/dac_router.py status`): auto-detects `NON-DAC` (brownfield), `DAC-v1` (legacy), or `DAC-v2` (active), shows languages/files/v2 gaps/agent roster/task states, and recommends the next command. |
| **Control** | `/dac:next` | `@dac-next` | **Auto-Detect Next Gate** (`scripts/dac_router.py next`): detects the exact next uncompleted gate for `NON-DAC`, `DAC-v1`, or `DAC-v2` and runs it immediately. |
| **Adoption** | `/dac:adopt` | `@dac-adopt` | **Whole-Codebase Audit & v2 Migration Roadmap**: audits any non-plugin or v1 repo (architecture, Tarjan SCC cycles, complexity hotspots, test gaps), freezes stable/shipped subsystems in `.agents/checkpoints/project-checkpoint.json`, and generates `docs/V2_ADOPTION_ROADMAP.md` + `docs/SPECIFICATION.md`. |
| **Phase 0.5** | `/dac:elicit` | `@dac-elicit` | **Spec Elicitation** (`spec-elicitation`, Gate `G-Elicit`): greenfield or brownfield double-grilling to produce `docs/SPECIFICATION.md`. |
| **Phase 1.0** | `/dac:decompose` | `@dac-decompose` | **Spec Decomposition** (`spec-decomposition`): Fractal Dynamic Sizing across `L1–L5` (Slices, Modules, Stories, Units, Functions/Constructs; never `L0`). |
| **Phase 1.5** | `/dac:grill` | `@dac-grill` | **Spec Grilling** (`spec-grilling`, Gate `G-Spec`): Complex Algorithm Inventory + A/B/C/D live-search options and contract audit. |
| **Phase 1.6** | `/dac:tasks` | `@dac-tasks` | **Atomic Task Definition**: defines, adds, or refines atomic tasks in `.agents/v2/blueprint-tasks.json` (`external_key`, `target_file`, dedicated file vs. `shared_slot`, `blocked_by` DAG, `Wave 0..N` preview, Context Mind Map, 5-Layer Validation `L1–L5`, Multi-Role Sign-Off slots). |
| **Phase 1.75** | `/dac:materialize` | `@dac-materialize` | **Hybrid C GPU-Grid Materializer** (`scripts/materialize_blueprint.py` + `skeleton_verifier.py`): creates dedicated files, barrels, `shared_slot` markers, Kahn topological `Wave 0` unblocked-first ordering, `BLOCKED BY` Mind Maps, and validation cards. |
| **Phase 2.0** | `/dac:queue` | `@dac-queue` | **Rust Task Queue Daemon** (`crates/dac-queue-d`): starts SQLite WAL server, seeds `lane-manifest.json` (`POST /tasks/seed`), and mints single-use Anti-Sybil tickets (`POST /admin/mint-ticket`). |
| **Phase 2.1** | `/dac:run` | `@dac-run` | **Parallel Implementers**: launches parallel subagents (`POST /agents/signup` once -> `agent-1..N`, `claim`, `write-slot` if shared, `submit`). |
| **Phase 2.2** | `/dac:review` | `@dac-review` | **Independent Review & Patch Loop**: runs `1..N` AI Council Reviewers (hard `403 SELF_REVIEW_FORBIDDEN`) and `0..M` Patchers/Batchers. |
| **Phase 2.3** | `/dac:portal` | `@dac-portal` | **Zero-AI Review Portal** (`blueprint-review-portal`, `scripts/build_review_site.py`): compiles offline interactive review website. |
| **Phase 3.0** | `/dac:merge` | `@dac-merge` | **Cascading Promotion** (`scripts/process_review_decisions.py`): drains `decisions-queue.jsonl` for ordered upward merges (`L5 -> main`). |
