---
name: deterministic-quality-gates
description: Zero-AI Python 3.11+ deterministic 10-gate verification engine (Tree-sitter, SARIF 2.1.0, anti-gaming suppression guard, Winnowing/Baxter/SourcererCC clone detection, CC/CogC/MI/Posnett metrics, LCOM4/Tarjan SCC DAG, 5-layer spec conformance, diff coverage, anti-hollow-test auditor, and diff-scoped mutation). Use on every Unit, Story, Module, Slice, and Whole-Repo PR.
---
# Deterministic Quality Gates (10-Gate Zero-AI Engine)

Replace probabilistic LLM self-audits with deterministic, fail-closed Python 3.11+ verification producing byte-identical `gate-report.json` and OASIS SARIF 2.1.0 (`results.sarif`) artifacts that Reviewing Councils cannot override.

## When to Use

- Before opening or merging any Function, Unit, Story, Module, Slice, or Patch PR.
- During Brownfield Day-0 Full Codebase Baseline Audits (`--tier whole-repo --baseline-init`).

## Steps

1. **Run the Unified Deterministic Gate CLI**:
   - Execute `python3 scripts/deterministic_gate.py --tier <unit|story|module|whole-repo> --base-ref <base> --out-json gate-report.json --out-sarif results.sarif`.
   - Enforce fail-closed exit codes (`0` clean, `1` gate violation, `2` broken toolchain/spec) and ignore any environment-variable bypass flags.

2. **Enforce All 10 Quality Gates**:
   - **G-Elicit**: Verified `.agents/elicitation/elicitation-ledger.json` + dated live sources.
   - **G-Spec**: 100% Review-by-Q&A ledger complete, 0 P0 smells, 0 DMN/FSM defects, 0 doc clones, 0 shipped-slice mutations.
   - **G0 (Build/Lint/Anti-Gaming)**: 0 compiler/type/lint errors, 0 unauthorized inline suppressions (`eslint-disable`, `# noqa`, `#[allow]`, `//nolint`), 0 config downgrades, 0 deleted/skipped tests.
   - **G1 (Tests/Coverage/Oracles)**: 100% passing, `>= 90%` diff line & `>= 85%` diff branch coverage, 0 assertion-free/tautological/self-mocking tests, `>= 80%` diff-scoped mutation score at Story/Module/Slice tiers (`cargo-mutants --in-diff`, `gremlins --diff`, `stryker --incremental`, `mutmut`).
   - **G2 (Security)**: 0 Critical/High/Medium findings (`security-audit`), 0 leaked secrets, `@mitigates TM-*` verified, and memory-safety/FFI checks when `ffi_assessment.recommended: true`.
   - **G-Complexity**: `CC <= 6` (cap 10, blocker `> 15`), `CogC <= 10` (blocker `> 15`) + file-level CogC delta check, MI regression ratchet (`< 50` with high complexity or PR drop `> 10`), Posnett & structural readability (`SLOC <= 50`, nesting `<= 2`, params `<= 4`).
   - **G-Redundancy**: `< 3%` duplicated normalized AST tokens on new production code, 0 cross-unit Type-1/2 clones `>= 40` tokens (Winnowing), 0 unextracted Type-3 clusters (`Sim >= 0.80`, count `>= 3`).
   - **G-Conform**: 100% AST export/signature & disjoint ownership match, 0 Tarjan SCC import cycles, `LCOM4 < 3`, 0 breaking `oasdiff` OpenAPI changes, 100% `@implements`/`@verifies` joined with passing JUnit XML, 100% golden conformance vectors, and `< 50ms` p95 threading assertions.
   - **G-Docs**: 100% public APIs documented, MADRs synced, Mermaid Sprint Kanban matches `checkpoint.json`.
   - **G-Review**: Independent Reviewing Council consumes `gate-report.json` + `results.sarif` via `scripts/post-pr-report.sh --gate-report gate-report.json`.

## Gotchas

- Reviewing Councils may NEVER override a failing deterministic gate.
- On Brownfield repos, lock legacy debt in `.agents/quality-baseline.json` so thresholds tighten monotonically without blocking Clean-as-You-Code PRs.
