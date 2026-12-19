# X-Trust v1.0.0 PREMIUM FINAL — HF06-G10
Automatic / Smart Guided / Expert — consolidated development candidate, 2026-12-20.

## Verified parent
G09 ZIP SHA-256 994541a02792203990292da737949de2e43ee5aaf3fdbb381ff8bb0e057c21ac; manifest 530/530; GitHub HEAD a0a8f2be282105d63996fb8f39409cec56786fdd, TREE 35e19eaab05fc1362bbe810cf8749823d1cb36f5. Previous backup and branch retained.

## Implemented
- Unified workflow-mode selector in existing AURORA preprocessing panel; TR/EN, Dark/Light unchanged. Mode is independent of split method and is included in saved draft, workflow configuration and fitted manifest.
- Automatic: deterministic, bounded, explicit staging of numeric median for occasional missing IID numeric features and low-cardinality one-hot (dedicated missing/unseen channels). No automatic row removal, outlier clipping, feature selection, high-cardinality or target encoding, resampling, class weights, time windows or causal imputation. Sparse, mixed, nonfinite, protected, already transformed and exact-target-copy features are not automatically transformed. Step/column/cell budgets enforced. User reviews, runs and approves through existing Pipeline Registry.
- Smart Guided: individually select a valid recommendation; model-dependent scaling and domain-reviewed IQR clipping are manual choices. Conflicting or stale selections rejected. Existing detailed imputation/encoding diagnostics retained.
- Expert: diagnostics only, existing full manual pipeline editor and scientific guards. Mode changes invalidate fitted approval; the selected steps are not silently changed. Exact unchanged staged recipes preserve prior recommendation history across mode changes; manually altered or imported recipes are not falsely attributed to a policy.
- Raw outer-training only diagnostics; no holdout values select suggestions. Source, role/split basis, training IDs, policy hash, selected method/reason, draft hash and approval requirement recorded. Server stages recommendations only against the current fitted mode and checks training/split basis before committing a new fitted result.
- Single-model and Model Arena experiment reports include preprocessing mode/decision provenance through the shared model engine. CV on an outer-train-selected draft is explicitly conditional; it is not an independent policy-selection or nested policy evaluation.
- Existing G08/G09 capabilities and approved role/pipeline/protocol boundaries retained. CNN smoke runner uses a native Qt event loop instead of polling via QTest.qWait, resolving the previous inconclusive timeout in Linux offscreen; production CNN training engine unchanged.
- PowerShell 5.1 source acceptance command added, including all prior gates, G10 mode QML and CNN QML.

## Limitations
No automatic task-specific optimization or model-dependent treatment without review. Recommendations from earlier outer training are not claimed to be fold-local method selection; fitting remains fold-local and independent test evaluation is needed. Decision provenance is session/fitted-manifest metadata rather than a portable replay of policy decisions (draft import preserves mode/steps). Repeated manual modifications are treated as manual/imported unless the exact staged history remains applicable. G11 handles the expanded Studio UI, G12 the full scientific advisor/provenance expansion. Time-series resample remains a raw training diagnostic as in G09. No physical Windows or EXE run; Linux runtime Python 3.12.16, PySide6 6.8.3. Quality target not independently scored.

## Evidence
Final regression: 947 PASS, 1 SKIP, 4 existing MLP convergence WARNING, exit 0. Five new targeted tests passed. Real Qt mode workflow, baseline startup, G08 single + Arena, G09 temporal + walk, CNN regression/classification/Sequence Arena passed. Architecture and Windows dependency lock structural check passed. Exact Linux runtime evidence included; physical Windows acceptance not run.
