# S001B-02-A — Intelligent Preprocessing Foundation
2026-12-18 | CANDIDATE — Windows physical acceptance pending.

Baseline: exact HF11-C3 accepted ZIP SHA-256 f81f7ad49d980e7fdef8557507ea5fd9075564e67d0888af2213896ac28cab2a.
HF11-C3 owner-reported 15/15 PASS, dark/light/charts 8/10. Existing checkpoint remains untouched.

Implemented: four integrated dashboard tabs, seeded grouped/random split or ordered split; optional exact-row dedup; protected target; fit on training only; mean/median/mode, standard/min–max/robust scaling, IQR/Z clipping, log1p, ordinal/one-hot, feature removal; staged ordered pipeline; aligned paginated before/after snapshots; real split and missing-count graphs; audit and exclusive ZIP export with provenance and fit parameters. TR/EN and Aurora apply. No dependencies added.

Local validation: 37 targeted pytest tests (including 13 preprocessing); architecture PASS; QML demo, science dashboard, chart and preprocessing runtime smoke PASS (Linux offscreen Qt 6.8.3); screenshots checked. Windows physical gates not run here.

Scope boundaries: raw retained-feature duplicates and explicitly chosen groups stay together; not a guarantee against all leakage. Ordered mode assumes chronological input, not verified timestamps. Random split is not stratified. Numeric methods treat nonnumeric/nonfinite features as missing; mode fills blanks only. Ordinal codes are arbitrary. Input max 2 million cells, 40 operations; one-hot expansion 256 output columns/32 training categories per feature. Remaining blanks, nonfinite tokens and identifier columns need review. Export retains target in each partition; no model fitting, CV, pipeline reapplication to future data, KNN/interpolation, advanced power transforms or user-defined thresholds in this step. This is not a completed product or an accepted release.
