---
name: spec-grilling
description: Phase 1.5 full-docbase Review-by-Q&A verification gate (Gate G-Spec). Use immediately after spec-decomposition to verify every generated algorithm, technical approach, YAML contract, DMN/FSM table, threading/FFI budget, security control, and doc-level anti-redundancy check before starting implementation.
---
# Spec Grilling (Phase 1.5 / Gate G-Spec)

Verify the entire generated docbase from `spec-decomposition` via structured Review-by-Q&A so the user audits every algorithm, architecture choice, and contract without reading dozens of raw Markdown files.

## When to Use

- Immediately after `spec-decomposition` generates the 6-level docs (`Slice -> Module -> Story -> Unit -> Function`), single `BACKLOG.md`, `SHARED_PATTERNS.md`, and YAML contracts.
- Strictly before initializing the Sprint Kanban (`scripts/gh-kanban-sync.sh init`) or spawning leaders.

## Steps

1. **Run Deterministic Pre-Grill Audit (Zero AI)**:
   - Execute `python3 scripts/quality/spec_linter.py docs/ --extract-decisions --check-immutability` to populate `.agents/grilling/verification-ledger.json`.
   - Flag ISO/IEC/IEEE 29148 Femmer smells, EARS syntax violations, DMN decision-table overlaps/gaps, FSM unreachable/deadlock states, doc-level Winnowing/Jaccard copy-paste clones (`>= 30` tokens or `Sim >= 0.75`), missing `execution_model` / `ffi_assessment` blocks, and any mutation of shipped slices.

2. **Execute 4-Pass Review-by-Q&A Walkthrough**:
   - Present batches of 5-7 decision cards tagged `[STAKEHOLDER]`, `[PM]`, or `[TECH]` across 4 passes until `pending == 0`:
     - **Pass 1**: Global Architecture, Shared Kernel (`PAT-*`), and Strict Merge Order.
     - **Pass 2**: Algorithms, Data Structures, Technical Approaches, DMN/FSM, `<50ms` Threading, and FFI/WASM Choices.
     - **Pass 3**: Edge Cases, Pre-Mortem Failure Modes, 5 UI States, and STRIDE Security/Compliance Controls.
     - **Pass 4**: Dynamic K-Unit Slicing, Atomic `fn-1..F` Boundaries, Golden Conformance Vectors, and Non-Goals.
   - Format every `[VERIFY-DECISION]` card with exact `file:section`, a 2-3 line summary of what was generated, `Option A: Keep as generated [Recommended]`, concrete alternatives `B`/`C`, and `D: Custom / Defer` to support fast-track batch replies.

3. **Materialize Amendments & Enforce Gate G-Spec**:
   - Immediately patch any amended section in `docs/`, commit a numbered MADR 4.0.0 record in `docs/tech/decisions/NNNN-<slug>.md`, and re-run `spec_linter.py --require-ledger-complete`.
   - Unlock Sprint execution only when `spec_linter.py` exits with code `0` (0 pending ledger items, 0 P0 smells, 0 doc clones, 0 DMN/FSM defects).

## Gotchas

- Do not skip `[VERIFY-DECISION]` cards for algorithms or approaches; the user relies on Q&A to audit generated docs instead of reading raw files.
- Never allow copy-pasted boilerplate across stories; extract shared logic into `SHARED_PATTERNS.md` (`PAT-*`).
