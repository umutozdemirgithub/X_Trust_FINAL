# S001B-03-E02-HF05 — training workflow draft
Status: development checkpoint; NOT a Windows acceptance candidate.
Baseline: HF04-R03 (unchanged); immediate parent HF05 roles draft manifest SHA-256 4bfa2909972e77b4dd924ece5469444539d59c8d18b10b9b299c2b090b144adf.

Implemented in HF05 so far:
- Separate sidebar data roles (target, predictors, time, group, identifier) before preprocessing. Preprocessing has a role summary/edit link rather than a duplicate editor.
- Separate Model Selection and Training navigation. Model Selection holds the task, model catalog, single/multi-model selection, metric selection and model/network parameters. Training holds validation, seed, evaluation confirmation, run actions, progress and results. Experiment/Report destinations have direct navigation links.
- Single model metrics are display selections, not a restriction of the calculated/exported metrics. Multi-model comparison has its own metric selection.
- CNN consumes the shared QML data role selections, not duplicate CNN role editors. Its existing distinct raw numeric CSV / chronological split protocol is retained and disclosed in the UI. CNN architecture fields are in Model Selection; training/split controls are in Training. Sequence Arena remains accessible.
- Exploratory multi-target role editors moved to data roles; model config and execution placed in their respective sections.
- Added configuration-change warnings and test-confirmation reset; corrected CNN single-result fold metric/chart visibility. Backend lifecycle and invalidation still require full verification.
- Existing AURORA styling retained in source; actual visual fidelity is not yet tested.

Validation in available environment:
- 6 role unittests PASS.
- Node workflow_logic_smoke.js PASS: actual extracted QML JS navigation, metric display selection, CNN parameter validation with mock fixtures. Not a Qt runtime test.
- Python compileall and source architecture check PASS.
- Updated existing Qt interaction smoke scripts to exercise new routes. Not run in this environment (PySide6 / torch / pytest unavailable).
- No full regression, QML runtime, Windows executable build or physical acceptance on this draft.

Remaining before freeze: audit authoritative backend role/config state and result invalidation, export/experiment state, verify CNN/DNN/classical/arena UI interactions, responsive dark/light and TR/EN checks, full automated regression, Windows packaging and physical acceptance. Do not publish this draft as final. Reuse approved wheelhouse; no new dependency introduced.

## State integration draft (next checkpoint)
Immediate parent: HF05 training draft manifest SHA-256 afbce0740ffdebff987470e41172ad8c411e6fbcf5046f70fe663682311bb872.

- Added a dependency-free Python workflow ledger for preprocessing, single model (including DNN), comparison, CNN/sequence Arena, exploratory multi-target, and fold generation. Each operation has a revision and lifecycle (NOT_RUN/RUNNING/CURRENT/STALE/FAILED/CANCELLED). Draft changes during an active run produce a stale result, and rerunning preprocessing invalidates dependent fitted experiments. Raw CNN has its own role/config signature.
- Bridge receives QML draft snapshots, owns result freshness, rejects overlapping compute operations, and guards structured exports and current model reports. Selecting an experiment preserves its originating revision; stale experiment exports are deliberately blocked rather than silently treating history as current. Cancellation of comparison never publishes a partial ranking.
- QML uses backend state for dirty/stale badges, status text, and current export enablement. Seed/role/validation changes are tracked by signatures, including programmatic input changes. Test confirmations are reset when relevant inputs change. Shared lab result slots clear overwritten comparisons and exploratory outputs.
- Tests added to TEST_E02.bat and existing real Qt smoke scripts (stale model/comparison/fold export checks).
- Executed: 15 dependency-free workflow role/state unittests PASS; Node navigation/metric/parameter fixture PASS; architecture audit PASS; Python compileall PASS.
- Remaining limitations: Qt runtime, actual model training integration and all Windows smoke tests NOT executed in this environment (PySide6, torch, pytest absent). Central ledger is an in-memory freshness layer, not a persistent project/session serializer; QML owns draft editors and the scientific engines validate typed run requests. Chart image/copy-as-image paths still require separate provenance review. No additional Python packages or wheels introduced.
- Next: run actual Qt/Windows comprehensive interaction and regressions, review chart/export provenance, responsive TR/EN dark/light, then final acceptance package. No final GitHub/Drive publication at this draft checkpoint.

## Scientific reporting and chart integration draft
Immediate parent: HF05 STATE draft manifest SHA-256 a2dffddac12af10b23685a5891b1273aaf4611db0281f9be45bfa6815376262b.

- Added scientific-analysis freshness to the Python ledger. Changing selected variables invalidates analysis report copying and scientific chart export until recalculation.
- Captures requested run configuration, UUID, UTC, original source file SHA-256, configuration SHA-256 and upstream fitted-preprocessing run ID (where relevant). Captured metadata is distinct from resolved engine parameters and CNN's canonical parsed-data hash.
- All 40 instances of the common QML Plot component now declare source channel (science, preprocessing, exploratory multi-target or model). PNG export requires a current matching run, no active worker, and matching Canvas render stamp. Backend checks state again after the save dialog. PNG includes non-destructive XTrust-Provenance tEXt metadata containing run metadata and chart descriptor hash; original plot data is not duplicated in metadata. Metadata is not a digital signature or proof of pixels.
- Scientific report copy, model ZIP, comparison JSON/CSV/XLSX, CNN JSON/Arena CSV and multi-target JSON carry run metadata (flat formats carry selected identity fields). Engine-specific fitted pipeline and fold-plan schemas remain unchanged. Existing file overwrite blocked on touched comparison/CNN/multi-target export paths.
- Fixed single-CNN results accidentally interpreted as Arena rankings; preserved prediction series.
- Tests: 22 dependency-free unittests passed (15 workflow/roles, 7 reporting/provenance), actual extracted QML JS fixture passed, architecture audit passed, Python compilation passed. Added Qt chart smoke checks and integrated new test file into TEST_E02.bat.
- Still not run: real PySide6/QML behavior, actual training regression, Windows build and physical acceptance (Qt, torch and pytest unavailable here). CNN and Arena bespoke canvases are not common Plot instances and this draft does not add new PNG buttons to those canvases. Historical structured export remains blocked; project/session persistence not implemented. No new packages or wheels. No final publication.

## Integrated Windows acceptance candidate
Parent report-draft manifest SHA-256 f0830084048417c7e181f501041f62660a27ccd4c16281ae452e4dc673342885.
- Candidate title/version and startup gate updated. Startup smoke now runs Qt event loop and verifies candidate title, required panes and initial workflow status.
- Fresh-folder ACCEPT_HF05.ps1: source manifest, exact 56-wheel approved-local-lock audit, 12 GiB conservative workspace disk preflight, offline no-cache install using X_TRUST_SHARED directly (no wheel copy or hard link), full prior E02 tests, new Qt CNN regression/classification/sequence Arena gate, onedir build, startup, EXE and distribution hashes. Logs/evidence ZIP collected; no automatic cleanup or final promotion.
- Physical acceptance checklist included. No change to approved dependency versions or package dependencies.
- Local tests executed: 26 dependency-free unittest checks, extracted QML JS fixture, architecture audit and Python compilation PASS. Actual classical model regression (3-fold R²=0.998959) and classification (3-fold Accuracy=0.973214) on supplied demo data, two-model comparisons and JSON/CSV/XLSX export PASS using local numpy 2.3.5 / scipy 1.17.0 / sklearn 1.8.0 / pandas 2.2.3.
- No Windows/Qt/PyTorch runtime or PowerShell execution here (dependencies/tools unavailable). Acceptance candidate is NOT accepted/frozen. Report provenance and all prior draft limitations still apply. The wheel audit checks the user's existing approved lock, not independent package publisher identity. Full regression and physical acceptance pending.
