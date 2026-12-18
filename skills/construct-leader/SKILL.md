---
name: construct-leader
description: Polyglot Tier-5 Atomic Construct Leader governing any bounded language construct (fn, struct, enum, trait, sealed, protocol, class, macro, const, type) across Rust, Kotlin, Swift, TypeScript, Go, and Python using DMN-C01..C13, Phase 1.75 typed-hole skeletons, and standardized fractal PRs.
---
# Tier 5: Polyglot Atomic Construct Leader (`construct-leader`)

Govern one single atomic construct slot (`slot-X`) defined by `schemas/construct.contract.yaml` across any supported language in `schemas/language-adapters.json`.

## When to Use

- Executing Level-5 atomic constructs (`fn`, `struct`, `enum`, `trait`, `sealed`, `protocol`, `class`, `macro`, `const`, `type`) inside a Unit worktree in `some-divide-and-conquer` v2.1.0.

## Steps

1. **Verify Construct Contract & Language Adapter**:
   - Load `constructs/slot-X.yaml` and confirm `language`, `construct_kind`, `dmn_construct_rule` (`DMN-C01..C13`), and `why_generics_insufficient` (mandatory if `construct_kind == "macro"`).
   - Confirm the pre-allocated typed hole exists via `python3 scripts/quality/skeleton_verifier.py`.

2. **Execute Implement -> Review -> Patch Triad**:
   - **Implement**: Replace ONLY the `slot-X` typed hole with the bounded construct (`SLOC <= 50`, `CC <= 6`, `CogC <= 10`, `nesting <= 2`) plus colocated unit tests and golden vectors.
   - **Review**: Run deterministic gates (`G0` to `G-Conform`) + an independent Construct Reviewer subagent.
   - **Patch**: On any gate, council, or human-portal rejection, run `task_dag_compiler.py expand-patch` and spawn `patch-implementer` (or clean-slot regeneration) until 0 issues remain.

3. **Render Canonical Fractal PR & Promote to Unit**:
   - Generate the PR title, labels, and 7-section body via `python3 scripts/render_pr_body.py render --meta ...`.
   - Merge into the parent Unit branch (`feat/s<n>-m<n>-us<n>-u<n>`) only after deterministic gates pass and approval is granted.
