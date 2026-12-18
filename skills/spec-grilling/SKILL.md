---
name: spec-grilling
description: Phase 1.5 full-docbase Review-by-Q&A verification gate (Gate G-Spec). Use immediately after spec-decomposition to surface a complete Complex Algorithm Inventory (where each algorithm is used, A/B/C options, and live-search alternatives) and verify every technical approach, YAML contract, DMN/FSM table, threading/FFI budget, security control, and doc-level anti-redundancy check before starting implementation.
---
# Spec Grilling (Phase 1.5 / Gate G-Spec)

Verify the entire generated docbase from `spec-decomposition` via structured Review-by-Q&A so the user audits every complex algorithm, architecture choice, and contract without reading dozens of raw Markdown files.

## When to Use

- Immediately after `spec-decomposition` generates the structured 6-level docs (`Slice -> Module -> Story -> Unit -> Function/Construct`), single `BACKLOG.md`, `SHARED_PATTERNS.md`, and YAML contracts.
- Strictly before initializing the Sprint Kanban (`scripts/gh-kanban-sync.sh init`) or spawning leaders.

## Steps

1. **Run Deterministic Pre-Grill Audit (Zero AI)**:
   - Execute `python3 scripts/quality/spec_linter.py docs/ --extract-decisions --check-immutability` to populate `.agents/grilling/verification-ledger.json`.
   - Flag ISO/IEC/IEEE 29148 Femmer smells, EARS syntax violations, DMN decision-table overlaps/gaps, FSM unreachable/deadlock states, doc-level Winnowing/Jaccard copy-paste clones (`>= 30` tokens or `Sim >= 0.75`), missing `execution_model` / `ffi_assessment` blocks, and any mutation of shipped slices.

2. **Build the Mandatory Complex Algorithm Inventory & Multi-Option Grilling**:
   - Before any implementation begins, extract **every complex algorithm** planned across the entire application into a complete **Complex Algorithm Inventory** table showing:
     - **Algorithm Name & Class** (e.g., graph traversal, scheduling, consensus, indexing, crypto, ML/heuristics, streaming/compression, layout/scoring)
     - **Exact Usage Location** (`Slice / Module / User Story / Unit / Function-or-Construct` and file path)
     - **Purpose, Input Scale & Complexity** (time/space complexity, latency/memory budget)
     - **Candidate Options (`A / B / C`)**
   - For each complex algorithm, present a dedicated `[VERIFY-ALGO]` grilling card with:
     - Exact location where it is used and why it is needed there
     - `Option A: Proposed algorithm [Recommended]` with concrete pros/cons
     - `Option B` and `Option C`: Concrete alternative algorithms with trade-offs (accuracy, latency, memory, implementation complexity, maintainability)
     - `Option D: Search for better approaches` (triggers live web research for state-of-the-art alternatives before locking the decision)
   - Never silently pick or bury a complex algorithm inside a story spec; the user must explicitly confirm every algorithm or choose an alternative.

3. **Execute 4-Pass Review-by-Q&A Walkthrough**:
   - Present batches of 5-7 decision cards tagged `[STAKEHOLDER]`, `[PM]`, or `[TECH]` across 4 passes until `pending == 0`:
     - **Pass 1**: Global Architecture, Shared Kernel (`PAT-*`), and Strict Merge Order.
     - **Pass 2**: Full Complex Algorithm Inventory (`[VERIFY-ALGO]` cards), Data Structures, Technical Approaches, DMN/FSM, `<50ms` Threading, and FFI/WASM Choices.
     - **Pass 3**: Edge Cases, Pre-Mortem Failure Modes, 5 UI States, and STRIDE Security/Compliance Controls.
     - **Pass 4**: Fractal Dynamic Sizing (`L1-L5`, Not `L0`), Atomic `fn-1..F` / `slot-X` Boundaries, Golden Conformance Vectors, and Non-Goals.
   - Format every `[VERIFY-DECISION]` card with exact `file:section`, a 2-3 line summary of what was generated, `Option A: Keep as generated [Recommended]`, concrete alternatives `B`/`C`, and `D: Custom / Search Alternatives` to support fast-track batch replies.

4. **Materialize Amendments & Enforce Gate G-Spec**:
   - Immediately patch any amended section in `docs/`, commit a numbered MADR 4.0.0 record in `docs/tech/decisions/NNNN-<slug>.md` (including every confirmed or replaced complex algorithm), and re-run `spec_linter.py --require-ledger-complete`.
   - Unlock Sprint execution only when `spec_linter.py` exits with code `0` (0 pending ledger items, 0 P0 smells, 0 doc clones, 0 DMN/FSM defects).

## Gotchas

- Never skip `[VERIFY-ALGO]` or `[VERIFY-DECISION]` cards for complex algorithms or approaches; the user relies on this grilling stage to know every complex algorithm in the app, see exactly where it is used, and decide whether it fits or needs alternative research.
- Never allow copy-pasted boilerplate across stories; extract shared logic into `SHARED_PATTERNS.md` (`PAT-*`).
