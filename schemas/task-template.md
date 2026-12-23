# Task Specification & Multi-Sign-Off Ledger: `{{task_id}}`

| Field | Value |
| :--- | :--- |
| **Task ID** | `{{task_id}}` |
| **Tier / Parent** | `{{tier}}` -> `{{parent_task_id}}` |
| **Title** | {{title}} |
| **Status / Epoch** | `{{status}}` · `#e{{epoch}}` |
| **Write Mode (Hybrid C)** | `{{write_mode}}` |
| **Pre-Allocated File** | `{{file_path}}` |
| **Slot Marker** | `{{slot_marker}}` |
| **Dependencies (`depends_on`)** | {{depends_on}} |
| **Required Independent Reviewers** | `{{required_reviewers}}` |

## 1. Contract & Complexity Budget
- **Construct Kind / DMN Rule**: `{{construct_kind}}` · `{{dmn_rule}}`
- **Budget**: `SLOC <= 50`, `CC <= 6`, `CogC <= 10`, `Nesting <= 2`, `Params <= 4`
- **Shared Kernel Imports (`PAT-*`)**: {{shared_patterns}}
- **Objective**: {{objective}}

## 2. Deterministic Gate Checklist
- [ ] `G0` Syntax / Typecheck / Pedantic Lint
- [ ] `G1` Unit Tests & Golden Vectors
- [ ] `G2` Security & Timing / Boundary Audit
- [ ] `G-CC` Cyclomatic & Cognitive Complexity Budget
- [ ] `G-Conform` Contract & Disjoint Lane Ownership

## 3. Multi-Role Sign-Off Ledger (Append-Only — Zero Self-Review)

> **Hard Invariant (`dac-queue-d`)**: No `reviewer_id` may match the `implementer_id` or any `patcher_id` on this task (`HTTP 403 SELF_REVIEW_FORBIDDEN`).

### 3.1 Implementer Sign-Off
| Epoch | Implementer Agent ID | Fencing Token | Head SHA | Gates Green | Timestamp (UTC) | Signature Hash | Notes |
| :---: | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| `#e1` | _pending_ | — | — | — | — | — | — |

### 3.2 Independent Reviewer Sign-Offs (Supports 1..N Council Reviewers)
| # | Epoch | Reviewer Agent ID | Council Seat | Verdict | Findings | Timestamp (UTC) | Signature Hash | Notes |
| :-: | :---: | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| 1 | `#e1` | _pending_ | `primary-reviewer` | — | — | — | — | — |

### 3.3 Patcher / Batcher Sign-Offs (Supports 0..M Sequential or Batch Patchers)
| # | Epoch | Patcher Agent ID | Remediation Mode | Addressed Findings | Head SHA | Timestamp (UTC) | Signature Hash | Notes |
| :-: | :---: | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| — | — | _none yet_ | — | — | — | — | — | — |

### 3.4 Human Blueprint Portal Final Sign-Off
| Decision | Human Reviewer | Target Branch | Head SHA | Timestamp (UTC) | Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| _pending_ | — | `{{target_branch}}` | — | — | — |
