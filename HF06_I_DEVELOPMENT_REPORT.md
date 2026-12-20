# HF06-I — Professional Model Selection
Date: 2026-12-20
Baseline: HF06-H verified source candidate
- HEAD 1095b3b8b26e9365071c93c49f3c07c9f14c9d3e
- TREE 890e050703418ae71c12aae2a6d67a913e766b70
- ZIP SHA-256 6cd4f9f507f26e8baed125915eca9224a55e4f2337f2148a33d89444921c43db
- 630/630 baseline manifest entries verified; no original backup overwritten.

## Implemented
- Preserve existing 18 regression and 15 classification tabular estimators plus separate CNN discovery per task. Add model taxonomy, explicit task/protocol support, multiclass/probability and nested capability metadata. Catalog search works for single and multi-model lists; selected models survive search filters. Dark-theme search hint contrast and responsive comparison grid reviewed using a real offscreen Qt window capture.
- Preserve individual bounded model parameters, defaults, per-model multi parameters, metric choices and AURORA/TR/EN controls. Enforce LightGBM leaf/depth cross constraint in both UI routes.
- Explicit no-fit READY registration from Model Selection: locked CV or outer validation holdout, approved preprocessing and roles, test/nested selection prohibited. Candidate batch registration is atomic and repeatable; training consumes exact matching request/revision without duplicate attempts. Edited/reverted configurations cannot silently reuse an old candidate.
- Scientific preflight uses training-only data and immutable approved fold membership; rejects unsupported parameters, task/model, invalid protocol, class coverage, inappropriate synthetic resampling and class weighting, feature approval mismatches, bounded resources and unsupported DNN settings. Reuses existing estimators, candidate registry, scientific validation and execution gateways; never generates folds or calls fit for selection. Runtime fold-local checks are still mandatory. Existing pipeline approval compares the entire immutable fitted snapshot for integrity; no outer validation/test values or performance scores are used as selection signals.
- Existing direct Training Studio route remains available for backwards compatibility and runs the same preflight. Single-metric checkboxes remain presentation-only; full scientific metrics retained. Independent test is never a selection candidate. Nested evaluation is not a READY selection. Sequence CNN and multi-target exploratory workflow remain explicitly separate.
- No HPO/AutoML implementation, automatic model ranking or Arena role inference in this stage. HF06-J and subsequent stages remain separate. Native Windows requirements and frozen dependency lock unchanged.

## Validation scope
Added new dedicated backend regression tests and extended actual QML single- and multi-model smoke paths (READY receipt, no training, exact ID reuse, idempotency, filtering). All previous acceptance workflows remain in the unified gate. The initial regression found one AST test coupled to the prior direct pipeline require() location; the test now asserts the central gate is called before each worker/READY registration and includes all three approval checks, without removing scientific authorization. Linux source/Qt tests do not establish physical Windows EXE acceptance or a final quality score.

## Definitive source acceptance
1007 PASS, 1 SKIP (Windows kernel), 4 existing MLP convergence warnings, exit 0. 25/25 gates PASS; 19/19 actual Qt/QML scenarios and 5/5 simulated startup scale factors PASS. Linux Python 3.12.16 / PySide6 6.8.3. The final evidence archive and its exact 634-entry input manifest are embedded. All executable/test inputs match the tested source; only this report, PROJECT_STATE and new evidence (including real Qt EN/dark and TR/light previews; extra comparison smoke after locale toggle passed) change afterward. Final source manifest verified separately. No physical Windows or EXE acceptance, no final 9.8 quality rating.
