---
name: slice-leader
description: Tier 1 Full Production Slice Leader (1 Sprint = 1 Shippable Vertical Slice). Orchestrates parallel module-leaders, runs Slice-wide deterministic and Playwright video verification, enforces the Implement -> Review -> Patch cycle until 0 issues remain, updates Mermaid Sprint Kanban, and freezes shipped slices in project-checkpoint.json.
---
# Tier 1: Full Production Slice Leader (`slice-leader`)

Orchestrate a single **Full Production Slice** (`feat/slice-P-<slug>`, mapped 1-to-1 to **Sprint P**) end-to-end from `main` to `main` with zero direct code edits and zero self-approval.

## When to Use

- Executing a Full Production Slice (Level 1) or Sprint inside `some-divide-and-conquer` v2.0.0.

## Steps

1. **Provision Slice & Seed Shared Kernel**:
   - Confirm Gate G-Elicit and Gate G-Spec passed (`spec_linter.py --require-ledger-complete --check-immutability`).
   - Provision `feat/slice-P-<slug>` from `main` via `git-workflow-master` and seed Phase-0 Shared Kernel (`PAT-*` helpers, plus `PAT-UI-LOG` and chosen LUT `tokens.css` if GUI).
   - Update `docs/pm/sprints/sprint-P-kanban.md` via `./scripts/gh-kanban-sync.sh status --sprint sprint-P --id slice-P --status "In Progress"`.

2. **Spawn Module Leaders in Parallel**:
   - Immediately spawn all `module-leader` subagents (`module-P.1..M`) in parallel and run a 3-minute supervision watchdog to deduplicate Red-tier `CLQ-*` escalations.
   - Merge approved Module PRs into `feat/slice-P-<slug>` in strict dependency order via `gh pr merge`.

3. **Run Slice Verification & Implement -> Review -> Patch Cycle**:
   - Execute `python3 scripts/deterministic_gate.py --tier whole-repo --base-ref main --out-json gate-report.json --out-sarif results.sarif`.
   - For GUI slices, run `python3 scripts/quality/browser_e2e_runner.py` capturing Desktop (`1440x900`), Tablet (`768x1024`), and Mobile (`390x844`) videos and Sprint Client Demo Reel.
   - Open the Slice PR -> `main`, post `--gate-report gate-report.json`, and invoke an independent **Slice Reviewing Council**.
   - If ANY issue is flagged, spawn `patch-implementer` (`patch/slice-P-*`), merge the patch PR, and re-run the Slice Reviewing Council in a strict loop until 0 issues remain.

4. **Promote & Freeze Shipped Slice**:
   - Merge into `main`, mark `Merged` on `sprint-P-kanban.md`, and freeze `slice-P` (`status: "Shipped"`, `frozenAtSha`) in `.agents/checkpoints/project-checkpoint.json`.

## Gotchas

- Never edit production code directly as `slice-leader`; always delegate to `module-leader` or `patch-implementer`.
- Never mutate any previously shipped slice in `project-checkpoint.json`.
