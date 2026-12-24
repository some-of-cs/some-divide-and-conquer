---
name: dac-commands
description: Explicit Slash (/dac:*) and @-mention (@dac-*) command router for the some-divide-and-conquer pipeline (status, next, adopt, elicit, decompose, grill, tasks, materialize, queue, run, review, portal, merge). Supports NON-DAC brownfield repos, legacy DAC-v1 repos, and active DAC-v2 repos.
---
# Divide-and-Conquer Pipeline Command Router (`dac-commands`)

Route explicit `/dac:<command>` or `@dac-<command>` invocations directly to the exact pipeline phase, skill, and deterministic script without ambiguity.

## Command Dispatch Table

| Slash Command | `@` Alias | Target Phase & Action |
| :--- | :--- | :--- |
| `/dac:status` | `@dac-status` | Run `python3 scripts/dac_router.py status --repo <path>` — auto-detects `NON-DAC` (brownfield), `DAC-v1` (legacy), or `DAC-v2` (active), reports languages/files/v2 gaps/agent roster/task states, and recommends the exact next command. |
| `/dac:next` | `@dac-next` | Run `python3 scripts/dac_router.py next --repo <path>` to auto-detect the next uncompleted gate across `NON-DAC`, `DAC-v1`, or `DAC-v2` and execute that stage immediately. |
| `/dac:adopt` | `@dac-adopt` | Audit any non-plugin or v1 repository (architecture, Tarjan SCC dependency cycles, complexity hotspots, test gaps), freeze working/shipped subsystems in `.agents/checkpoints/project-checkpoint.json`, and generate `docs/V2_ADOPTION_ROADMAP.md` + `docs/SPECIFICATION.md`. |
| `/dac:elicit` | `@dac-elicit` | Load and execute `spec-elicitation` (Phase 0.5, Gate `G-Elicit`). |
| `/dac:decompose` | `@dac-decompose` | Load and execute `spec-decomposition` (Phase 1.0, Fractal Dynamic Sizing `L1–L5`, not `L0`). |
| `/dac:grill` | `@dac-grill` | Load and execute `spec-grilling` (Phase 1.5, Mandatory Complex Algorithm Inventory + A/B/C/D live-search options, Gate `G-Spec`). |
| `/dac:tasks` | `@dac-tasks` | Define, add, or refine atomic tasks in `.agents/v2/blueprint-tasks.json` (with `external_key`, `target_file`, dedicated file vs. `shared_slot`, `blocked_by` dependencies, `Wave 0..N` preview, Context Mind Map, 5-Layer Validation `L1–L5`, and Multi-Role Sign-Off slots) ready for `/dac:materialize`. |
| `/dac:materialize` | `@dac-materialize` | Run `python3 scripts/materialize_blueprint.py` (Hybrid C GPU-Grid: dedicated files, barrels, shared-slot markers, Kahn `Wave 0` unblocked-first ordering, `BLOCKED BY` Mind Maps & 5-Layer Validation cards) + `skeleton_verifier.py`. |
| `/dac:queue` | `@dac-queue` | Start native Rust `crates/dac-queue-d`, seed `lane-manifest.json` (`POST /tasks/seed`), and mint single-use Anti-Sybil tickets (`POST /admin/mint-ticket`). |
| `/dac:run` | `@dac-run` | Execute parallel Implementer subagents (`POST /agents/signup` once -> `agent-1..N`, `claim`, `write-slot` if shared, `submit`). |
| `/dac:review` | `@dac-review` | Execute Independent AI Council Reviewers (`1..N` reviewers, hard `403 SELF_REVIEW_FORBIDDEN`) and Patchers/Batchers (`0..M`). |
| `/dac:portal` | `@dac-portal` | Load `blueprint-review-portal` and compile the Zero-AI Interactive Review Portal (`scripts/build_review_site.py`). |
| `/dac:merge` | `@dac-merge` | Drain `decisions-queue.jsonl` via `scripts/process_review_decisions.py` for upward tier promotion (`L5 -> main`). |

## Execution Rule

- Whenever the user writes `/dac:<cmd>` or `@dac-<cmd>` (optionally followed by a target repo, slice, or task ID), immediately announce the matched stage in 1 line, verify its entry gate, and run the corresponding skill or script directly.
