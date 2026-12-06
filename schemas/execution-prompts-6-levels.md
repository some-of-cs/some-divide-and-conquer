# 6-Level Copy-Paste Execution Prompt Templates (`some-divide-and-conquer` v2.0.0)

`spec-decomposition` MUST generate a **self-contained, copy-paste-ready Execution Prompt** at **every one of the 6 hierarchy levels** so the user can launch autonomous execution at any granularity (**Full Project**, **Full Slice**, **Full Module**, **Full User Story**, **Full Unit**, or **Single Atomic Function**) with the **exact subagent headcount** declared upfront.

## Exact Subagent Headcount Formula (Any Level)

Let:

* $P$ = Production Slices, $M$ = Modules, $S$ = User Stories, $U$ = Units, $F$ = Atomic Functions inside the selected scope.

* Every tier runs the mandatory **Implement -> Independent Review -> On-Demand Patch** triad (zero self-approval).

| Scope Level | Generated Prompt Path | Active Subagents Formula | On-Demand Patch Pool | 
| ----- | ----- | ----- | ----- | 
| **Level 0: Full Project** | `docs/planning/PROJECT_EXECUTION_PROMPT.md` | `3 (Infra) + 1 (Main) + 2P + 2M + 2S + 2U + 3F` | `+1 patch-implementer` per tier with findings | 
| **Level 1: Full Production Slice** | `docs/user-stories/slice-P/README.md` | `3 (Infra) + 2 (Slice) + 2M + 2S + 2U + 3F` | `+1 patch-implementer` per tier with findings | 
| **Level 2: Full Module** | `docs/user-stories/slice-P/module-P.M/README.md` | `3 (Infra) + 2 (Module) + 2S + 2U + 3F` | `+1 patch-implementer` per tier with findings | 
| **Level 3: Full User Story** | `docs/user-stories/slice-P/module-P.M/us-P.M.S.0.md` (§9) | `3 (Infra) + 2 (Story) + 2U + 3F` | `+1 patch-implementer` per tier with findings | 
| **Level 4: Full Unit** | `docs/user-stories/slice-P/module-P.M/units/unit-i-PROMPT.md` | `2 (Infra: git+kanban) + 2 (Unit) + 3F` | `+1 patch-implementer` per failed review | 
| **Level 5: Single Atomic Function** | `docs/user-stories/slice-P/module-P.M/functions/fn-X-PROMPT.md` | `4 (1 function-leader + 1 specialist-implementer + 1 independent-reviewer + 1 on-demand patch-implementer)` | Included in count (`4` total) | 

*(Note: At Level 5, `3F` represents per function: `1 function-leader + 1 specialist-implementer + 1 independent function-reviewer`, plus `patch-implementer` spawned on demand whenever any gate or reviewer flags an issue.)*

## Level 0 Template — Full Project Execution Prompt

```
Execute the FULL PROJECT (<Project Name>) on <repo-url-or-workspace> (base: main) using some-divide-and-conquer v2.0.0 in full parallel mode.

### 1. Project Scope, Checkpoints & Contracts
- Monolithic Spec: `docs/SPECIFICATION.md` + `docs/elicitation/01..05-*.md` (Gate G-Elicit: APPROVED)
- Master Roadmap & Backlog: `docs/architecture/DECOMPOSITION_ROADMAP.md`, `docs/planning/BACKLOG.md`
- Shared Patterns & UI LUT: `docs/architecture/SHARED_PATTERNS.md`, `--ui-profile <001..100>` (`profiles/ui-ux-luts/<file>.json`)
- Project Checkpoint: `.agents/checkpoints/project-checkpoint.json` (NEVER modify any slice marked `status: Shipped`)
- Strict Slice Merge Order to `main`: `slice-1` -> `slice-2` -> ... -> `slice-P`

### 2. Exact Subagent Roster & Headcount (<TOTAL_ACTIVE> Active + On-Demand Patch Pool)
- **Shared Infrastructure (3)**: `git-workflow-master` (1), `github-projects-kanban` (1), `quota-sentinel` (1).
- **Tier 0 — Main Supervisor (1)**: Global orchestrator + Whole-Repo Gatekeeper Council.
- **Tier 1 — Production Slices (<2 * P>)**: <P> `slice-leader` + <P> independent Slice Reviewing Councils.
- **Tier 2 — Modules (<2 * M>)**: <M> `module-leader` + <M> independent Module Reviewing Councils.
- **Tier 3 — User Stories (<2 * S>)**: <S> `story-leader` + <S> independent Story Reviewing Councils.
- **Tier 4 — Units (<2 * U>)**: <U> `unit-leader` + <U> independent Unit Reviewing Councils.
- **Tier 5 — Atomic Functions (<3 * F>)**: <F> `function-leader` + <F> specialist implementers + <F> independent Function Reviewers.
- **On-Demand Remediation**: `patch-implementer` spawned at ANY tier (Function/Unit/Story/Module/Slice) whenever a deterministic gate or Reviewing Council flags >=1 issue, looping until 0 issues remain.

### 3. Mandatory Skills & Hard Invariants
- Skills: `preflight-git-gh`, `divide-and-conquer-orchestrator`, `runtime-escalation`, `deterministic-quality-gates`, `code-review-council`, `security-audit`, `github-projects-kanban`, `quota-sentinel`.
- Zero self-approval; non-overridable `scripts/deterministic_gate.py` JSON + SARIF 2.1.0 evidence; mandatory Mermaid Sprint Kanban updates via `scripts/gh-kanban-sync.sh`; zero copy-paste of `PAT-*` patterns; strict `execution_model` (<50ms multi-thread) and `ffi_assessment` compliance; Playwright `--headed`/`--headless` + `axe-core` + Sprint Client Demo Reel recording for web slices.
```

## Level 1 Template — Full Production Slice Execution Prompt (Sprint `P`)

```
Execute FULL PRODUCTION SLICE `slice-P` (<Slice Title> / Sprint `P`) on <repo-url-or-workspace> (base: main) using some-divide-and-conquer v2.0.0.

### 1. Slice Scope & Contracts
- Slice Branch: `feat/slice-P-<slug>` (base: `main`)
- Sprint Kanban: `docs/planning/sprints/sprint-P-kanban.md` (checkpoint: `.agents/checkpoints/sprint-P/checkpoint.json`)
- Modules in Slice (`M` total): `module-P.1` .. `module-P.M` (Merge order: `<order>`)
- Phase-0 Shared Kernel Seeding: Seed `PAT-*` helpers + Log UI primitives + `--ui-profile <LUT>` `tokens.css` on `feat/slice-P-<slug>` BEFORE branching modules.

### 2. Exact Subagent Roster & Headcount (<3 + 2 + 2M + 2S + 2U + 3F> Active + On-Demand Patch Pool)
- **Infrastructure (3)**: `git-workflow-master`, `github-projects-kanban`, `quota-sentinel`.
- **Tier 1 — Slice (2)**: `slice-leader` (1, 3m watchdog) + independent Slice Reviewing Council (1).
- **Tier 2 — Modules (<2 * M>)**: <M> `module-leader` + <M> Module Reviewing Councils.
- **Tier 3 — User Stories (<2 * S>)**: <S> `story-leader` + <S> Story Reviewing Councils.
- **Tier 4 — Units (<2 * U>)**: <U> `unit-leader` + <U> Unit Reviewing Councils.
- **Tier 5 — Functions (<3 * F>)**: <F> `function-leader` + <F> implementers + <F> Function Reviewers.
- **On-Demand**: `patch-implementer` in strict `Review -> Patch -> Re-Review` cycle at every tier until 0 issues remain.

### 3. Slice Verification & Freeze
- Run `python3 scripts/deterministic_gate.py --tier whole-repo --base-ref main --out-json gate-report.json --out-sarif results.sarif`.
- For UI slices, run `python3 scripts/quality/browser_e2e_runner.py --sprint sprint-P --record-client-reel` (WCAG 2.2 `axe-core`, 0 `<50ms` Long Tasks, `sprint-P-client-demo.mp4`).
- Merge to `main` after `GATE G-REVIEW APPROVED`, update `sprint-P-kanban.md` to `Merged`, and freeze `slice-P` (`status: Shipped`, `frozenAtSha`) in `.agents/checkpoints/project-checkpoint.json`.
```

## Level 2 Template — Full Module Execution Prompt (`module-P.M`)

```
Execute FULL MODULE `module-P.M` (<Module Title>) on branch `feat/module-P.M-<slug>` (base: `feat/slice-P-<slug>`) using some-divide-and-conquer v2.0.0.

### 1. Module Scope & Contracts
- User Stories (`S` total): `us-P.M.1.0.yaml` .. `us-P.M.S.0.yaml`
- Shared Patterns Required: `<PAT-* list from SHARED_PATTERNS.md>`
- Architecture Layer Rules: Strictly obey `DECOMPOSITION_ROADMAP.md` import DAG (0 cycles, LCOM4 < 3).

### 2. Exact Subagent Roster & Headcount (<3 + 2 + 2S + 2U + 3F> Active + On-Demand Patch Pool)
- **Infrastructure (3)**: `git-workflow-master`, `github-projects-kanban`, `quota-sentinel`.
- **Tier 2 — Module (2)**: `module-leader` (1, 3m watchdog) + independent Module Reviewing Council (1).
- **Tier 3 — Stories (<2 * S>)**: <S> `story-leader` + <S> Story Reviewing Councils.
- **Tier 4 — Units (<2 * U>)**: <U> `unit-leader` + <U> Unit Reviewing Councils.
- **Tier 5 — Functions (<3 * F>)**: <F> `function-leader` + <F> implementers + <F> Function Reviewers.
- **On-Demand**: `patch-implementer` looping with Reviewing Council until 0 issues remain.

### 3. Execution & Promotion
- Pre-scaffold module index files on `feat/module-P.M-<slug>` -> spawn all `<S>` `story-leader`s in parallel -> cascading merge Stories -> run `deterministic_gate.py --tier module` -> post PR report via `post-pr-report.sh --gate-report gate-report.json` -> Council + `patch-implementer` loop until `APPROVED` -> update `sprint-P-kanban.md`.
```

## Level 3 Template — Full User Story Execution Prompt (`us-P.M.S.0`)

```
Execute FULL USER STORY `us-P.M.S.0` (<Story Title>) on branch `feat/us-P.M.S.0-<slug>` (base: `feat/module-P.M-<slug>`) using some-divide-and-conquer v2.0.0.

### 1. Story Contract & Non-Negotiable Constraints
- Contract Files: `us-P.M.S.0.md` + `us-P.M.S.0.yaml`
- Execution Model: `thread_placement: <main_thread|background_single|background_multi_thread>`, `sub_50ms_realtime_budget: <true|false>`, `target_p95_latency_ms: <N>`
- FFI Contract: `recommended: <true|false>`, `bridge_technology: <tech>`
- UI Profile: `<LUT ID or none>` | Golden Conformance Vectors: `<spec/.../*.json>`
- Units (`K` total): `unit-1.yaml` .. `unit-K.yaml` (100% disjoint file ownership)

### 2. Exact Subagent Roster & Headcount (<3 + 2 + 2K + 3F> Active + On-Demand Patch Pool)
- **Infrastructure (3)**: `git-workflow-master`, `github-projects-kanban`, `quota-sentinel`.
- **Tier 3 — Story (2)**: `story-leader` (1, 1m watchdog) + independent Story Reviewing Council (1).
- **Tier 4 — Units (<2 * K>)**: <K> `unit-leader` + <K> Unit Reviewing Councils.
- **Tier 5 — Functions (<3 * F>)**: <F> `function-leader` + <F> implementers + <F> Function Reviewers.
- **On-Demand**: `patch-implementer` looping until 0 issues remain.

### 3. Execution & Promotion
- Seed story base contract on `feat/us-P.M.S.0-<slug>` -> spawn all `<K>` `unit-leader`s in parallel -> cascading merge Units `1 -> ... -> K` -> run story integration tests + diff-scoped mutation + `deterministic_gate.py --tier story` + Playwright flows -> independent Story Council + `patch-implementer` loop -> merge into `feat/module-P.M-<slug>` -> update `sprint-P-kanban.md`.
```

## Level 4 Template — Full Unit Execution Prompt (`us-P.M.S.0/unit-i`)

```
Execute FULL IMPLEMENTATION UNIT `us-P.M.S.0/unit-i` (<Unit Scope>) inside isolated worktree `.worktrees/feat-us-P.M.S.0-unit-i-<scope>` (base: `feat/us-P.M.S.0-<slug>`) using some-divide-and-conquer v2.0.0.

### 1. Unit Contract & Disjoint Ownership
- Contract File: `units/unit-i.yaml`
- Owned Files ONLY: `<production files>`, `<test files>` (touching any other file fails Gate G-Conform)
- Shared Patterns Reused: `<PAT-*>` (zero copy-paste)
- Atomic Functions (`F` total): `fn-1.yaml` .. `fn-F.yaml`

### 2. Exact Subagent Roster & Headcount (<2 + 2 + 3F> Active + On-Demand Patch Pool)
- **Infrastructure (2)**: `git-workflow-master`, `github-projects-kanban`.
- **Tier 4 — Unit (2)**: `unit-leader` (1) + independent Unit Reviewing Council (1).
- **Tier 5 — Functions (<3 * F>)**: <F> `function-leader` + <F> specialist implementers (`<specialist-slug>`) + <F> independent Function Reviewers.
- **On-Demand**: `patch-implementer` looping until 0 issues remain.

### 3. Execution & Promotion
- Spawn `function-leader` subagents for `fn-1..F` -> verify all functions pass their micro-contracts -> run `deterministic_gate.py --tier unit --base-ref feat/us-P.M.S.0-<slug>` -> open Unit PR + post `--gate-report` -> Unit Reviewing Council + `patch-implementer` loop until `GATE G-REVIEW APPROVED` -> update `sprint-P-kanban.md`.
```

## Level 5 Template — Single Atomic Function Execution Prompt (`fn-X`)

```
Execute SINGLE ATOMIC FUNCTION `fn-X` (`<symbol>`) inside `<file_path>` (tests: `<test_file_path>`) on worktree `.worktrees/feat-us-P.M.S.0-unit-i-<scope>` using some-divide-and-conquer v2.0.0.

### 1. Function Micro-Contract
- Contract File: `functions/fn-X.yaml`
- Exact Signature: `<signature>`
- Complexity Ceilings: `SLOC <= 50`, `CC <= 6`, `CogC <= 10`, `Nesting <= 2`, `Params <= 4`
- Execution & FFI: `thread_placement: <mode>`, `target_p95_latency_ms: <ms>`, `ffi_recommended: <true|false>`
- Traceability Tags Required: `@implements <REQ-*>`, `@verifies <AC-*, TC-*>`, `@mitigates <TM-*>`

### 2. Exact Subagent Roster & Headcount (4 Subagents Total)
1. **`function-leader` (1)**: Orchestrates `fn-X` lifecycle and Kanban sync.
2. **Specialist Implementer (1, `<agency-catalog-slug>`)**: Writes `fn-X` + colocated unit tests + golden vectors (zero `PAT-*` duplication).
3. **Independent Function Reviewer (1, `code-reviewer`)**: Audits `fn-X` + `deterministic_gate.py --tier unit --files <file_path>` (never self-approves).
4. **On-Demand `patch-implementer` (1)**: Spawned immediately if ANY gate or reviewer finding appears, looping `Patch -> Re-Review` until 0 issues remain.

### 3. Exit Criteria
- `deterministic_gate.py --tier unit` exit code `0` (0 suppressions, 0 hollow tests, complexity within ceilings, 100% golden vectors passing, p95 latency verified).
- Independent Function Reviewer verdict: `APPROVED (0 issues)`.
- Sprint Mermaid Kanban updated via `scripts/gh-kanban-sync.sh`.
```
