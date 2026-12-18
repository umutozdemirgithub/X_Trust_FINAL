# X-Trust — Expanded research roadmap
2026-12-18. User-approved expanded direction, supplements unchanged S000 v1.1 baseline. Candidate stages require individual Windows acceptance.
- S001B-03-A foundation: seven baseline algorithms, binary and regression, real split/CV training.
- S001B-03-B sklearn expansion: SVR/SVM, Random Forest, Huber/Quantile, Extra Trees, boosting and other baseline models.
- S001B-03-C: XGBoost, LightGBM, CatBoost.
- S001B-03-D: MLP, multiclass OvR/OvO, multilabel, multi-output, class weighting.
- S001B-03-E: model arena, comparison, resource limits, cancellation, integration.
- S001B-04: grid/random/Optuna/Hyperopt, early stopping/pruning, Hyperband, multiobjective; inner-fold-only search.
- S001B-05: nested/repeated/group/Monte Carlo/LOO/walk/bootstrap validation, metric extensions, calibration/learning/validation curves, uncertainty and honest independent evaluation.
- S001B-06: SHAP beeswarm/force/waterfall/summary/dependence/interaction, LIME, PFI, PDP/ICE/ALE, error and group/season analysis.
- S001B-07: paired t/Wilcoxon/Friedman/McNemar, post hoc/multiplicity correction, effect size, corrected repeated CV inference, confidence intervals and assumptions.
- S001B-08: local Smart Advisor, parameter ranges, imbalance, overfit, target leakage, drift/skew and resource-aware guidance.
- S001B-09: experiments, dataset versions/hash, seeds, complete folds/configuration, timing/resource/versions, pip freeze/Docker, optional MLflow/W&B (no implicit network).
- S001B-10: publication-quality SVG/PDF/300/600 DPI PNG, JSON/YAML, PDF/DOCX/LaTeX/HTML reports, CSV/Excel/LaTeX tables, ONNX/PMML/Joblib only where model support and equivalence gates pass; trusted artifacts only.
- S001B-11: final integration, regression, Windows packaging, performance and acceptance.
No future-stage item claimed implemented in S001B-03-A. Advanced model families and deployment remain pending.

## Approved deep learning extension (2026-12-18)
Preserve existing S001B-03-E model arena and S001B-04 through 11 obligations; add subphases rather than overwrite them.
- S001B-03-D01: bounded sklearn MLP regression and binary classification; D02: multiclass OvR/OvO; D03: multilabel/multi-output and class weighting.
- S001B-03-E01: PyTorch core, CPU/GPU detection, architecture builder, DNN, training/validation separation.
- E02: CNN-1D/2D; E03: RNN, LSTM, GRU, BiLSTM, BiGRU; E04: CNN-LSTM, CNN-GRU, TCN, Transformer; E05: Autoencoder.
- E06: model arena integration, cancellation, resource limits, Optuna and Captum integration with later optimization/XAI phases.
- Sequence and image models require explicit input shape and leakage-safe splits; bidirectional models must not access future observations outside the input window. Each stage requires independent Windows acceptance. No planned model is claimed implemented.
