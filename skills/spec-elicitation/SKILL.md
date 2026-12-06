---
name: spec-elicitation
description: Multi-modal Phase 0.5 specification elicitation and double-grilling skill (Gate G-Elicit). Use when starting a new software project from scratch (Greenfield), extending or auditing an existing codebase (Brownfield), selecting job scope, choosing a tech stack, or generating docs/SPECIFICATION.md and business/system diagrams with live web-verified sources.
---
# Spec Elicitation (Phase 0.5 / Gate G-Elicit)

Transform a raw idea, walkthrough, or existing codebase into a live-web-verified monolithic specification and business/system diagram suite through mandatory pre-generation and post-generation grilling.

## When to Use

- Starting a Greenfield project from scratch or a Brownfield project on an existing repository.
- Eliciting requirements via camera/real-world walkthrough, interactive Q&A, documents, or Reverse Engineering.
- Scoping a specific software engineering job (`full-stack`, `backend-only`, `frontend-only`, `ui-ux-only`, `cybersecurity-blue-team`, `cybersecurity-red-team`, `devops-sre`, `data-engineering-mlops`, `qa-test-automation`, `mobile-cross-platform`, `desktop-native`, or `audit-or-refactor-only`).
- Running an agile Sprint N+1 spec delta without modifying shipped slices.

## Steps

1. **Ask Job Scope & Project Origin First**:
   - Confirm `--job-scope` (one or more of the 12 disciplines) and save `.agents/job-scope.json`.
   - Ask whether the project is **Greenfield** (from scratch) or **Brownfield** (existing codebase).
   - For Brownfield projects, read the entire codebase, run all applicable deterministic gates (`scripts/deterministic_gate.py --tier whole-repo --baseline-init`), generate `docs/tech/00-codebase-baseline-audit.md` with a quality scorecard and prioritized P0/P1/P2 suggestions, lock legacy debt in `.agents/quality-baseline.json`, and record the legacy system as an immutable baseline in `.agents/checkpoints/project-checkpoint.json`.

2. **Choose Elicitation Modality**:
   - Ask the user how they prefer to share context: camera/screen walkthrough, interactive Q&A, document/competitor dump, Reverse Engineering, or hybrid.

3. **Run Mandatory Live Web Research & Tech Stack Grilling**:
   - Search the live web for every library version, API capability, pricing/compliance rule, and architecture pattern recommended; log dated URLs in `.agents/elicitation/sources.json`. Never rely on stale cutoff assumptions.
   - Ask if the tech stack is fixed (verify latest stable/LTS versions via live search) or grill across team expertise, `<50ms` latency/FFI needs, hosting/cost, data/multi-tenancy, compliance, and GUI needs to recommend 2-3 verified stack options and commit `docs/tech/decisions/0001-tech-stack.md`.
   - If the job includes a GUI, invoke `ui-ux-log-and-luts-pipeline` (Brand/Persona/White-Label + Hybrid Top-10 LUT Matrix).

4. **Pre-Generation Grilling (Hard Blocker)**:
   - Tag every question card by audience track: `[STAKEHOLDER]`, `[PM]`, or `[TECH]`.
   - For Brownfield items, use Keep / Refactor / Modernize / Drop cards.
   - Do not generate the monolith or diagrams until `pre_gen_grilling_pending == 0` AND the user explicitly approves that elicitation is complete.

5. **Generate Three-Track Monolith & Business/System Diagrams**:
   - Write `docs/stakeholder/` (Problem & Value Prop, Business Model & ROI, Executive Roadmap), `docs/pm/` (Personas & User Journeys, Functional Specs & Non-Goals), and `docs/tech/` (`SPECIFICATION.md`, System Flow & Architecture Diagrams, Approaches & Live Sources).
   - On Sprint N+1 re-runs, append a dated delta under `docs/elicitation/deltas/sprint-N-<slug>.md` without mutating shipped slices.

6. **Post-Generation Grilling Against Generated Assets**:
   - Grill the user directly against every generated section and diagram to confirm 100% factual accuracy AND user comprehension of every trade-off, failure mode, and constraint.
   - Patch any mismatch immediately and record Gate G-Elicit sign-off in `.agents/elicitation/elicitation-ledger.json`.

## Gotchas

- Never generate `docs/tech/SPECIFICATION.md` or Mermaid diagrams before explicit user approval of completed elicitation.
- Never rewrite specs of already-shipped slices; always append forward deltas.
