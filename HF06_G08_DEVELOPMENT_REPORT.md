# X-Trust v1.0.0 PREMIUM FINAL — HF06-G08 recovery / candidate
Date: 2026-12-20. This is a consolidated development candidate, not a final Windows release.

## Recovery audit
- G07 ZIP SHA-256: 7a5c3505ccf214bba25b8e4b246402ff3d8c8045ae0ccccd458163715a61951f; 498/498 source manifest entries match.
- GitHub branch checkpoint/hf06-g07-hf09m, HEAD 521a55b7b17ebcc9648c925f5d0dcc6fe317eb33, TREE ade9521b25828a8dc7523e1c908e745a0838b0e2 and annotated tag v1.0.0-hf06-g07-hf09m verified. All 499 ZIP file Git blob hashes match the remote tree after CRLF→LF normalization; no unmatched paths.
- Full backup locally verified: SHA-256 5db9080c18b7c5cc11f1ff78fc5e6ec43e0ee14b21195d267f334c04efee04d8, all 90 embedded archived SHA-256 values match BACKUP_MANIFEST.json, CRC good. Its manifest explicitly excludes G08.
- Prior conversation recovery retrieved implementation/test names (imbalance.py, fit_imbalance_fold, imbalance_diagnostics) and reported work, but no actual source bytes. No G08 branch/commit or matching named archive returned by GitHub, Drive or Library search. No deletion or repeat backup/cleanup was performed.
- Rebuilt G08 independently using the verified G07 code. Earlier reported G08 passes were not treated as evidence of this version.

## Implementation and validation
| Gate | Implementation |
|---|---|
| G08-A | RandomOverSampler, RandomUnderSampler, SMOTE, SMOTENC, ADASYN via pinned imbalanced-learn; balanced sample weights |
| G08-B | Minority k feasibility, finite/shape/budget checks, categorical safety, incompatible validation and task rejection |
| G08-C | Fold-derived balanced sample weights (n / K n_c); 12 supported estimator families tested; existing model-specific class weights cannot be combined |
| G08-D | Resampling only after fold-local approved preprocessing, no mutation of Prepared or fold IDs, no evaluation resampling, reproducible matrix/label and ID digests |
| G08-E | Balanced accuracy, macro-F1, MCC, geometric mean of class recall, support and per-class recall; undefined values remain null |
| G08-F | Before/after fold-class counts, common axis scale, evaluation recall chart; experiment export preserves data |
| G08-G | Smart Guided review-only advice; no automatic changes to approved pipeline. Baseline and weights-first guidance, minority feasibility and evaluation prevalence warnings |
| G08-H | Tabular single-model and Arena routes; configuration captured in experiment provenance, G-Mean selectable, identical original memberships |
| G08-I | Bilingual AURORA controls, train-only guidance, stale-run signature, guardrails and plots. Existing G07 role publication, QML syntax, chart property collision and Arena argument dispatch repaired (actual runtime findings) |
| G08-J | Full regression + focused tests + source manifest and one consolidated ZIP; Windows physical gates pending |

All six methods run on a training fold only. Random sampling records a digest of the sampled source IDs; synthetic observations have no invented source IDs. Evaluation uses original, unresampled partitions. ADASYN may not produce exact class equality; actual post-sampling counts are reported. SMOTENC supports explicit unscaled ordinal categories mixed with continuous predictors. One-hot, target/frequency/count encoding and missing-indicator interpolation are blocked; binary numeric predictors must be categorically declared before synthetic sampling. All resampling is blocked for explicit grouped/temporal protocols and timestamp/group roles. Class weights may be used under those protocols. Non-default G08 methods are fail-closed for nested CV, DNN, and the separate approved feature-engineering route; sequence and multi-output are not part of this G08 route. KNN class weights are unsupported and rejected. This conservatism avoids unsupported scientific combinations rather than silently falling back.

## Actual gates
- Full Linux Python 3.12.16 regression: **936 passed, 1 skipped (Windows kernel), 4 warnings (pre-existing MLP convergence), exit 0**.
- Focused G08: **38 passed, exit 0**.
- Qt 6.8.3 offscreen Data Hub smoke and G08 single + Arena smoke PASS; startup smoke exit 0.
- Architecture audit and hash-lock syntax PASS. Windows package build, Windows Python 3.11.9 runtime and physical visual acceptance NOT RUN.
- CPU PyTorch 2.10.0+cpu, sklearn 1.8.0, imbalanced-learn 0.14.2, sklearn-compat 0.1.7; exact Linux versions recorded in evidence.
- The first full run lacked PyTorch (2 failures); after CPU runtime installation all regression failures disappeared. Logs of final run are included.
- Existing G07 tracked CRLF files normalized to LF in this new package so Git tree and source ZIP content can be verified identically; .gitattributes enforces LF on checkout. Original archives unchanged.

## Windows handoff
Use a newly prepared isolated Python 3.11.9 environment, not an accepted reference environment. Install pinned G08 additions if necessary with the included acceptance script. The script performs automated source gates, not an EXE build or physical acceptance.
Next: HF06-G09 Time-Series Preprocessing; then G10–G13 as specified. Do not mark HF06 physically accepted.
