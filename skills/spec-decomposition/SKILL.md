---
name: spec-decomposition
description: Transform monolithic specifications, PRDs, RFCs, financial models, marketing plans, or research documents into a 6-level Agile hierarchy with fractal dynamic sizing across L1-L5 (Slices, Modules, User Stories, non-blocking Implementation Units 1..K, and Functions/Constructs; excluding L0 whole project), a project-specific Review Slices Registry for higher-tier reviews (L3-L0), an Architecture Decomposition Roadmap, and a complete docs/user-stories/ specification suite.
---
# Monolithic Specification Decomposition Skill

Use this skill whenever the user provides a monolithic specification, architecture RFC, product requirements document (PRD), financial model, marketing campaign brief, healthcare protocol, GIS pipeline, or research document and wants to build it using the **Divide-and-Conquer** workflow.

If `.agents/field-profile.json` exists in the workspace (or `--field <FIELD_PROFILE>` is passed), load the active field's sizing rubric from `profiles/fields.json` (default: `software`).

## 1. Six-Level Fractal Decomposition Hierarchy (`L0-L5`)

- **L0 — Whole Project (`main`)**: The singular root system / repository. **Not dynamically sized** (dynamic sizing applies only when splitting subprojects; for a single project, `L0` is fixed as the whole).
- **L1 — Full Production Slices / Sprints (`slice-1..P`)**: Dynamically sized shippable vertical slices.
- **L2 — Modules (`module-P.1..M`)**: Dynamically sized architectural subsystems or bounded contexts within each Slice, with an explicit **Cross-Module Merge Order to `main`**.
- **L3 — User Stories / Deliverables (`us-P.M.1.0..us-P.M.S.0`)**: Dynamically sized end-to-end feature or domain deliverables within each Module, executing in parallel inside isolated `.worktrees/`.
- **L4 — Implementation / Execution Units (`unit-1..K`)**: Dynamically sized, pure deliverable production slices within each User Story running 100% in parallel with disjoint file ownership.
- **L5 — Atomic Functions / Constructs (`fn-1..F` / `slot-X`)**: Dynamically sized bounded constructs (`SLOC <= 50`, `CC <= 6`, `CogC <= 10`, `Nesting <= 2`, `Params <= 4`) inside each Unit.

## 2. Fractal Dynamic Sizing Matrix (`L1-L5`, Not `L0`)

> [!IMPORTANT]
> **Dynamic Sizing Applies Fractally Across `L1-L5` (Not `L0`)**: Never force any tier into an arbitrary fixed child count (such as "always 5 units" or "always 3 modules"). `L0` is the whole project (fixed root), while every decomposed tier from **`L1` to `L5`** (**Slices**, **Modules**, **User Stories**, **Units**, and **Functions/Constructs**) is dynamically sized using the weighted 4-dimension score $S_{\text{tier}}$ below.

### Step 2.1: Score Any Decomposed Tier (`L1-L5`) Across 4 Dimensions ($D_1..D_4$)
Includes both **Code Metrics (`--field software|game-dev`)** and **Deliverable/Knowledge Metrics (`--field product|marketing|finance|research|healthcare|gis`)**:

| Dimension | Weight | Score = `1` | Score = `2` | Score = `3` | Score = `4` |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **$D_1$: Functional / Deliverable Surface** *(endpoints/components or document sections/channels/models/hypotheses)* | **35%** | 1-2 distinct items | 3-4 distinct items | 5-6 distinct items | 7+ distinct items |
| **$D_2$: Artifact Volume** *(Production LOC or words/sheets/assets)* | **25%** | $< 300$ LOC *(or $< 1,000$ words / 1-2 sheets)* | $300 - 700$ LOC *(or $1,000 - 2,500$ words / 3-4 sheets)* | $700 - 1,400$ LOC *(or $2,500 - 5,000$ words / 5-6 sheets)* | $> 1,400$ LOC *(or $> 5,000$ words / 7+ sheets)* |
| **$D_3$: Logic / Analytical Complexity** *(Algorithmic or analytical/regulatory modeling)* | **20%** | Simple CRUD / static UI / narrative summary | Validation / state machine / structured synthesis | Crypto / streaming / dual-protocol / multi-scenario sensitivity | Concurrency / distributed consensus / multi-variable statistical or regulatory modeling |
| **$D_4$: Orthogonal Boundaries** *(Independent subsystems/files/modules/chapters)* | **20%** | 1-2 boundaries | 3-4 independent boundaries | 5-6 independent boundaries | 7+ independent boundaries |

Compute the weighted score for the target tier (`L1` Slices, `L2` Modules, `L3` Stories, `L4` Units, or `L5` Functions/Constructs):
$$S_{\text{tier}} = (0.35 \times D_1) + (0.25 \times D_2) + (0.20 \times D_3) + (0.20 \times D_4)$$

### Step 2.2: Field-Specific $D_1$ & $D_2$ Reference Presets (`profiles/fields.json`)

| `--field` Flag | Auto-Enabled Divisions | $D_1$ (35% Surface) & $D_2$ (25% Volume) |
| :--- | :--- | :--- |
| **`software`** *(default)* | `engineering,security,testing` | **$D_1$**: Entities/endpoints; **$D_2$**: Production LOC (under 300 to over 1,400) |
| **`product`** | `product,design,project-management,research` | **$D_1$**: User flows/personas/screens; **$D_2$**: Spec depth (under 800 to over 4,000 words) |
| **`marketing`** | `marketing,paid-media,sales,design` | **$D_1$**: Channels/funnels/creatives; **$D_2$**: Asset count & copy volume |
| **`finance`** | `finance,specialized,support` | **$D_1$**: Models/statements/scenarios; **$D_2$**: Schedules, formulas & sensitivity tables |
| **`research`** | `academic,research,specialized` | **$D_1$**: Hypotheses/sections/datasets; **$D_2$**: Word count & citation density |
| **`healthcare`** | `healthcare,security,academic,support` | **$D_1$**: Clinical pathways/protocols; **$D_2$**: Evidence tables & regulatory modules |
| **`game-dev`** | `game-development,spatial-computing,design,testing` | **$D_1$**: Mechanics/systems/shaders/levels; **$D_2$**: Script LOC or scene asset count |
| **`gis`** | `gis,engineering,testing` | **$D_1$**: Layers/pipelines/projections; **$D_2$**: Spatial scripts & dataset schemas |

### Step 2.3: Map $S_{\text{tier}}$ to Dynamic Child Count ($K$)

| Weighted Score ($S_{\text{tier}}$) | Dynamic Count ($K$) | Sizing Rationale & Target Granularity |
| :---: | :---: | :--- |
| **$1.00 - 1.25$** | **1-2** | Compact scope (avoid over-splitting trivial boundaries) |
| **$1.26 - 2.00$** | **3** | Focused 3-part partition |
| **$2.01 - 2.55$** | **4** | Medium 4-part orthogonal partition |
| **$2.56 - 3.10$** | **5** | Standard rich 5-part partition |
| **$3.11 - 3.55$** | **6-7** | Large multi-component surface |
| **$3.56 - 4.00$** | **8+ (or Split Parent)** | Mega-scope: partition into 8 orthogonal children or split the parent tier |

## 3. Hard Invariants for Implementation Units

### Invariant A: Pure Deliverable Production Only (Zero Validation-Only Units)
- **Every unit $1..K$ MUST produce real primary artifacts** (production source code + unit tests in `--field software|game-dev`; drafted sections, financial models, protocols, spatial layers, or campaign assets + self-checks in non-software fields).
- **STRICTLY PROHIBITED**: Creating a blocking "review-only" or "validation-only" unit whose job is writing integration tests or peer review for sibling units. Higher-tier reviews (`L4 Unit`, `L3 Story`, `L2 Module`, `L1 Slice`, `L0 Project`) are modeled as first-class `review_only` tasks in the DAG after their child branches merge.

### Invariant B: Zero Inter-Unit Blocking (100% Parallel Execution)
- Units $1..K$ MUST NOT depend on unmerged artifacts from sibling units.
- Enforce **Disjoint File/Module Ownership**, **Story Base Contract Seeding** (Phase 1.75 typed-hole skeletons), and **Independent Verification**.

## 4. Mandatory Decomposition Output Artifacts

Before spawning leaders or running Phase 1.5 (`spec-grilling`), generate:

1. `docs/architecture/DECOMPOSITION_ROADMAP.md` (global Module DAG, `L1-L5` dynamic sizing breakdown, Strict Branch Promotion Chain `L5 fn -> L4 unit -> L3 story -> L2 module -> L1 slice -> (L0 project + Human Review) -> main`, and Cross-Module Merge Order).
2. **`docs/architecture/REVIEW_SLICES.yaml` (Mandatory Project-Specific Review Slices Registry)**:
   - Define the exact domain-specific **Review Slices** up front from the project's actual subsystems and technical stack—never use hardcoded generic defaults (e.g., never include `gpu-programming` in a project with no GPU code).
   - Examples by project type:
     - *GPU / Media Engine*: `design`, `gpu-programming`, `linking-folder-arch`, `memory-safety`
     - *Payment SDK / Backend*: `api-contracts`, `crypto-webhooks`, `linking-folder-arch`, `idempotency-security`
     - *Web / GUI App*: `ui-ux-design`, `state-and-api`, `linking-folder-arch`, `a11y-security`
   - These exact `review_slices` are grilled in `/dac:grill`, embedded verbatim in `.agents/v2/blueprint-tasks.json` during `/dac:tasks`, and strictly required by `/dac:materialize` (`scripts/materialize_blueprint.py`) to fan out parallel review tasks at `L3 Story`, `L2 Module`, `L1 Slice`, and `L0 Project`.
3. `docs/planning/BACKLOG.md` and `docs/architecture/SHARED_PATTERNS.md` (`PAT-*` canonical helpers, zero copy-paste).
4. Machine-verifiable YAML contracts (`us-P.M.S.0.yaml`, `units/unit-i.yaml`, `constructs/slot-X.yaml` / `functions/fn-X.yaml`) including `execution_model` (`<50ms` realtime budget) and `ffi_assessment`.
5. Per-Slice/Module `README.md` with copy-paste Execution Prompts (`schemas/execution-prompts-6-levels.md`) and 6-section User Story specs (`Spec Kit / Gherkin / Traceability`, `Technical Plan + Activity/Sequence Mermaid`, `Disjoint Folder Tree`, `Dynamic Sizing & Agency Roster`, `STRIDE/OWASP/Global Privacy Security Gateway`, `Validation Gates`).
6. An explicit **Complex Algorithms Used** tag in every technical plan so Phase 1.5 (`spec-grilling`) can immediately compile the full **Complex Algorithm Inventory** and grill the user on options (`A/B/C` or live-search alternatives).

## 5. Execution Sequence After Decomposition

1. Complete all roadmap, `REVIEW_SLICES.yaml`, `BACKLOG.md`, `SHARED_PATTERNS.md`, YAML contracts, and User Story docs.
2. **Immediately run Phase 1.5 (`spec-grilling`, Gate `G-Spec`)** to grill every complex algorithm (exact usage location + multi-option comparison), the project-specific `REVIEW_SLICES.yaml`, and all architectural decisions before execution.
3. Run `/dac:tasks` (writing `.agents/v2/blueprint-tasks.json` with the locked `review_slices`), then `/dac:materialize` (`scripts/materialize_blueprint.py` + `skeleton_verifier.py`), then `/dac:queue` and `/dac:run`.
