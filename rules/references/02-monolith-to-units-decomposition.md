# Reference 02: Turning Monolithic Docs into 6-Level Slices, Modules, Stories, Dynamic Units & Atomic Constructs

## 1. The 6-Level Fractal Decomposition Pipeline (`L0`–`L5`)

```text
L0: Whole Project (Fixed Root — Not Dynamically Sized)
  └── L1: Production Slices / Sprints 1..P (Dynamically Sized)
        └── L2: Modules 1..M (Dynamically Sized Bounded Contexts / Subsystems)
              ├── docs/user-stories/slice-P/module-P.M/README.md (Overview, Story Index & Copy-Paste Prompt)
              └── L3: User Stories M.1..M.S (Dynamically Sized Feature / Domain Deliverables)
                    └── L4: Implementation Units 1..K (Dynamically Sized Parallel, Non-Blocking Vertical Slices)
                          └── L5: Atomic Functions / Constructs 1..F (Dynamically Sized Bounded Slots: SLOC<=50, CC<=6)
```

## 2. Fractal Dynamic Sizing Matrix Across `L1`–`L5` (Not `L0`)

`L0` is the whole project (singular root, not dynamically sized). Every decomposed tier from **`L1` to `L5`** (**Slices**, **Modules**, **User Stories**, **Implementation Units**, and **Atomic Functions/Constructs**) is dynamically sized—never forced into an arbitrary fixed count like 5.

Compute the **Tier Decomposition Score ($S_{\text{tier}}$)** across 4 dimensions using the active `--field` preset (`profiles/fields.json`):

| Dimension | Weight | Score `1` (Low) | Score `2` (Medium) | Score `3` (High) | Score `4` (Very High) |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **1. Functional / Deliverable Surface ($D_1$)** | $35\%$ | 1–2 items (endpoints/components or sections/channels/models/hypotheses) | 3–4 items | 5–6 items | 7+ items |
| **2. Artifact Volume ($D_2$)** | $25\%$ | $< 300$ LOC *(or $< 1,000$ words / 1–2 sheets)* | $300 - 700$ LOC *(or $1,000 - 2,500$ words / 3–4 sheets)* | $700 - 1,400$ LOC *(or $2,500 - 5,000$ words / 5–6 sheets)* | $> 1,400$ LOC *(or $> 5,000$ words / 7+ sheets)* |
| **3. Logic / Analytical Complexity ($D_3$)** | $20\%$ | Simple CRUD / UI layout / narrative summary | State transitions / validation / structured synthesis | Crypto / streaming / multi-scenario sensitivity | Concurrency / distributed consensus / multi-variable statistical or regulatory modeling |
| **4. Orthogonal Boundaries ($D_4$)** | $20\%$ | 1–2 files/modules/chapters | 3–4 independent files/modules/chapters | 5–6 independent files/modules/chapters | 7+ independent files/modules/chapters |

$$S_{\text{tier}} = 0.35 D_1 + 0.25 D_2 + 0.20 D_3 + 0.20 D_4$$

### Recommended Dynamic Child Count ($K$) per Tier (`L1`–`L5`)

| Tier Score ($S_{\text{tier}}$) | Recommended Count ($K$) | Typical Profile |
| :---: | :---: | :--- |
| **$1.00 - 1.25$** | **1–2** | Small feature, config module, or compact 2-section deliverable |
| **$1.26 - 2.00$** | **3** | Focused 3-part partition (entity, client, handler or 3-part study) |
| **$2.01 - 2.55$** | **4** | Multi-endpoint resource, full-stack slice, or 4-channel campaign |
| **$2.56 - 3.10$** | **5** | Standard rich tier (domain + operations + pagination/scenarios + edge cases) |
| **$3.11 - 3.55$** | **6–7** | Large multi-component subsystem or multi-schedule model |
| **$3.56 - 4.00$** | **8+ (or Split Parent)** | Very large tier; either split into 8 orthogonal children or split the parent tier |

## 3. Pure Deliverable Production Only & Non-Blocking Unit Invariant

1. **Pure Deliverable Production Only**:
   - Each unit $u_i \in \{1..K\}$ MUST produce real primary artifacts (source code + unit tests in software; drafted sections, models, or campaign assets + self-checks in non-software).
   - **Prohibited**: Creating a blocking "Unit $K$: Integration Tests & Review for Units $1..K-1$" unit. Such a unit cannot run in parallel with Units $1..K-1$ and violates the non-blocking invariant.
2. **Zero Inter-Unit Blocking**:
   - Before spawning Unit Leaders/Implementers $1..K$, pre-allocate Phase 1.75 typed-hole skeletons and shared contracts on the story base branch (`feat/us-P.M.S.0-<slug>`) and partition units into disjoint files/modules/chapters so all $K$ units build, verify, and run concurrently in parallel without waiting on one another.

## 4. Required Decomposition Deliverables & Phase 1.5 Complex Algorithm Grilling Handoff

Every `spec-decomposition` run MUST generate:
1. **Master Architecture Roadmap (`docs/architecture/DECOMPOSITION_ROADMAP.md`)**: Including the module dependency DAG, `L1`–`L5` fractal dynamic sizing breakdown, and the **Strict Cross-Module Merge Order to `main`**.
2. **`BACKLOG.md` & `SHARED_PATTERNS.md` (`PAT-*`)** plus machine-verifiable YAML contracts (`us-P.M.S.0.yaml`, `units/unit-i.yaml`, `constructs/slot-X.yaml`).
3. **Per-Slice/Module `README.md` with Copy-Paste Execution Prompts** (`schemas/execution-prompts-6-levels.md`) and **6-Section User Story Spec Kit Docs** (`Spec Kit`, `Technical Plan + Activity/Sequence Diagram`, `Disjoint Folder Tree`, `Dynamic Sizing & Specialist Agents`, `Security Gateway`, `Validation Gates`).
4. **Mandatory Handoff to Phase 1.5 (`spec-grilling`, Gate `G-Spec`)**: Every Technical Plan must tag any complex algorithm used so Phase 1.5 builds the complete **Complex Algorithm Inventory** (showing exact usage location, `A/B/C` candidate options, and live-search alternatives) for explicit user approval before Phase 1.75/1.8 execution begins.
