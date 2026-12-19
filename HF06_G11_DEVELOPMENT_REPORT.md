# HF06-G11 — AURORA Preprocessing Studio candidate

Date: 2026-12-20. Existing native PySide6/QML project; no Streamlit or Windows build changes.

## Parent integrity
Verified G10 ZIP SHA-256 48f260ff33366269102cf7b13035ddc1134e87f495b1844f2b3a94ff38377d1a,
549/549 manifest entries. GitHub parent HEAD 8a8c67dc46328a36109c5e85aeef3f1f7a130386,
TREE 6638dd1c39acae9f9bb49fa567966637bbabb91e. Prior checkpoints untouched.

## Development
- Existing 42-method catalog searchable by family and keyword, ordered steps show parameters and retain reorder/remove actions, terminal-role constraints before adding, workflow KPI and approval visibility.
- Explicit fitted source-to-output lineage records source column/index/role, primary and derived outputs, applied methods. No output-name heuristic; protected non-feature roles cannot be compared.
- Training-only fitted comparison joins immutable source-row IDs rather than array positions. All/changed/missing/unchanged filters, 25-row pages, textual status including derived/removed. Missing includes blank and nonfinite tokens. Numeric plots restricted to scalar pairs, shared histogram bins and deterministic scatter sample up to 500. The axes may have different units after transformations; this is an audit, not causal or out-of-sample evidence.
- Full paired training CSV export uses untruncated values, IDs, output channel and status; exclusive write; no dataset mutation or implicit export. Up to 100,000 training rows. Ordinary existing partition previews remain available under their existing policy.
- Current fitted result and idle gates; editing the draft makes comparison and export stale until rerun. PNG export uses existing provenance gate.
- Advanced draft serialization preserves and validates previously lost parameters, predictor roles and terminal roles. Explicit lineage is part of the fitted manifest.
- AURORA layout retained, Dark/Light and TR/EN retained; actual language toggle preserves current preprocessing target, mode and fitted status in test. Broader language switching permutations not exhaustively tested. Existing Model Arena selection reset handlers guarded during locale transition.
- No new resampling/training engine semantics added here. Scientific Advisor and comprehensive provenance consolidation remain G12.

## Validation
Linux Python 3.12.16, Qt/PySide6 6.8.3; Windows requirement remains Python 3.11.9.
Full backend: 951 passed, 1 skipped, 4 existing MLP convergence warnings, exit 0 (G10: 947).
Targeted suite: 39 passed. New tests cover source IDs, filter/paging/export and no overwrite,
holdout perturbation invariance, derived/removed outputs and protected roles, temporal lineage,
advanced draft roundtrip and validation.
Real offscreen Qt scripts: baseline, G08 imbalance, G09 temporal, G10 workflow modes,
G11 studio, CNN regression/classification/arena. Studio smoke exercises selection,
fit, paired audit, filter, export, actual locale switch, and stale blocking.
Dark EN and Light TR screenshots captured from actual Qt runtime.
See evidence/HF06_G11_* for logs and artifacts.
No physical Windows or EXE run; no 9.8/10 claim. ACCEPT_HF06_G11.ps1 is a Windows
PowerShell 5.1 source-gate entry point (no build or destructive changes).
Next: HF06-G12 Scientific Advisor & Provenance; G13 consolidation/regression,
then combined HF06 physical acceptance and remaining H–U plan.
