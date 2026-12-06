---
name: runtime-escalation
description: Phase 2.5 reversibility-tiered mid-implementation ambiguity escalation protocol. Use whenever any leader or implementer hits missing, contradictory, or high-impact requirements mid-flight to avoid silent guessing while keeping unaffected parallel worktrees running.
---
# Runtime Escalation (Phase 2.5)

Handle ambiguities discovered mid-implementation using a 4-tier reversibility framework so parallel worktrees never stall unnecessarily and agents never guess on money, access, legal, or wire-contract rules.

## When to Use

- During parallel execution at any tier (`slice-leader`, `module-leader`, `story-leader`, `unit-leader`, `function-leader`, or `patch-implementer`) when code reveals an unspecified edge case or contradiction.

## Steps

1. **Classify the Ambiguity by Reversibility Tier**:
   - **Green (Reversible Internal)**: Private helper decomposition, local variable naming, or internal algorithm choice strictly within spec bounds. Act autonomously and note briefly in the PR report.
   - **Amber (Semi-Reversible Local)**: Non-breaking log/error wording or local default not pinned by spec. Proceed with the safest, most restrictive default and log an `[ASSUMPTION-AMBER]` record in `.agents/clarifications/assumptions.json` with a 1-line undo path.
   - **Red (Irreversible / Policy / Semantic)**: Any ambiguity affecting money/rounding, auth/access control, legal/privacy/PII, wire/API schemas, FSM transitions, `<50ms` concurrency guarantees, or cross-module boundaries. Never guess.
   - **Black (Prohibited)**: Editing specs/ACs to match buggy code, inserting unauthorized lint suppressions, or deleting/skipping failing tests. Strictly forbidden and hard-blocked by Gate G0.

2. **Non-Blocking Escalation for Red-Tier Items**:
   - Write a structured ticket to `.agents/clarifications/pending/CLQ-<story>-<unit>-<seq>.json` with exact file/line, affected `REQ`/`AC`, 2-4 enumerated options (`A`/`B`/`C`), diff impact, and one `[Recommended]` option.
   - Transition ONLY the blocked item to `Needs Clarification` via `./scripts/gh-kanban-sync.sh status --sprint sprint-N --id <id> --status "Needs Clarification" --ticket <CLQ-ID>` and continue any unblocked functions/tests in the worktree.

3. **Watchdog Deduplication & Atomic Resolution Broadcast**:
   - Story (1m) and Module/Slice (3m) watchdogs deduplicate overlapping tickets across sibling worktrees into a single `<30s` decision card for the user.
   - Once resolved, commit the ruling atomically as a new MADR 4.0.0 file + explicit spec amendment, write `.agents/clarifications/resolved/<CLQ-ID>.json`, and resume affected worktrees.

## Gotchas

- Never pick a permissive interpretation on Red-tier ambiguities.
- Never interrupt the user for Green-tier internal choices.
