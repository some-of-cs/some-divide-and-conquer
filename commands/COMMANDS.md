# Divide-and-Conquer Pipeline Commands (`/dac:*` & `@dac-*`)

Invoke any stage directly using a slash command (`/dac:<cmd>`) or `@`-mention (`@dac-<cmd>`). Each command validates the previous gate before executing its process.

| Order | Slash Command | `@` Alias | Phase | Exact Process & Skill Invoked | Entry Gate |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **0** | `/dac:status` | `@dac-status` | Any | Show current phase, active agents (`agent-1..N` + model/effort), task counts by state, and pending sign-offs | None |
| **0** | `/dac:next` | `@dac-next` | Auto | Auto-detect the last completed gate from `.agents/` and run the exact next process in sequence | Auto |
| **1** | `/dac:elicit` | `@dac-elicit` | **0.5** | Run `spec-elicitation` (Greenfield/Brownfield discovery, tech stack, `docs/SPECIFICATION.md`, Gate `G-Elicit`) | Repo init |
| **2** | `/dac:decompose` | `@dac-decompose` | **1.0** | Run `spec-decomposition` (6-level hierarchy `L0–L5`, Fractal Dynamic Sizing on `L1–L5` excluding `L0`, `BACKLOG.md`, `SHARED_PATTERNS.md`, YAML contracts) | `G-Elicit` |
| **3** | `/dac:grill` | `@dac-grill` | **1.5** | Run `spec-grilling` (Mandatory **Complex Algorithm Inventory** with exact usage locations + A/B/C/D live-search options, 4-pass Q&A, Gate `G-Spec`) | Decomposition complete |
| **4** | `/dac:materialize` | `@dac-materialize` | **1.75** | Run `scripts/materialize_blueprint.py` (Hybrid C GPU-Grid pre-allocation: dedicated files + barrels + `shared_slot` markers + per-task Context Mind Map + 5-Layer Validation cards) + `skeleton_verifier.py` | `G-Spec` |
| **5** | `/dac:queue` | `@dac-queue` | **1.8** | Start native Rust `crates/dac-queue-d`, seed `.agents/dag/lane-manifest.json` (`POST /tasks/seed`), and mint single-use Anti-Sybil tickets (`POST /admin/mint-ticket`) | Skeleton green |
| **6** | `/dac:run` | `@dac-run` | **2.0** | Launch parallel Implementer subagents (`POST /agents/signup` once -> `agent-1..N`, `POST /tasks/claim`, `write-slot` if shared, `submit`) | Queue seeded |
| **7** | `/dac:review` | `@dac-review` | **3.0** | Launch Independent AI Council Reviewers (`1..N` reviewers, hard `403 SELF_REVIEW_FORBIDDEN`) and Patchers/Batchers (`0..M`) until `AI_APPROVED` | Tasks `IN_REVIEW` |
| **8** | `/dac:portal` | `@dac-portal` | **4.0** | Compile Zero-AI Interactive Blueprint Review Portal (`scripts/build_review_site.py`) with Hierarchical PR Mind Map, Related PRs/Imports, and Review & Negotiation History | Tasks `AI_APPROVED` |
| **9** | `/dac:merge` | `@dac-merge` | **5.0** | Drain `decisions-queue.jsonl` via `scripts/process_review_decisions.py` for upward tier promotion (`L5 -> L4 -> L3 -> L2 -> L1 -> main`) or epoch-indexed patch injection | Portal decisions exported |

## Usage Examples
- `/dac:elicit some-commerce` — Start Phase 0.5 elicitation on a new or existing repo.
- `/dac:grill` — Launch Phase 1.5 Complex Algorithm Inventory & full-docbase grilling.
- `/dac:materialize --blueprint docs/blueprint.json` — Pre-allocate all Hybrid C folders, files, Mind Maps, and Validation cards.
- `/dac:next` — Inspect `.agents/` state and automatically run whichever stage is up next.
- `@dac-review slot-1.2.3.1.1` — Dispatch independent council reviewers (never the implementer/patcher) for a specific task or all `IN_REVIEW` tasks.
