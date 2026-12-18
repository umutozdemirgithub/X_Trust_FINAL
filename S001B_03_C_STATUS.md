# S001B-03-C — Advanced Boosting Engine
2026-12-18 | CANDIDATE — Windows physical acceptance pending; complete product not released.

## Accepted base
S001B-03-B source ZIP SHA-256 3ec6ed2b040fabf8b4b496c5cd6084ff74de2d75a5f24287cb5a8a00d2167116; exact source df87959968b51132966838cec834b45d8edcbb31; checkpoint commit 8e1dfe45f2636ae0f765e97572cbd31289c11409. Base untouched.

## Implemented
- Real XGBoost 3.1.3, LightGBM 4.6.0, CatBoost 1.2.8 regressors and binary classifiers; 16 regression, 13 classification models total. CPU-only, one thread, fixed seed and bounded complexity (no hard time guarantee).
- Dynamic per-family hyperparameters, validation including LightGBM leaves <= 2^depth, regularization, model-specific defaults, resource guards; CatBoost uses numeric preprocessed input, not native categorical training yet. No new implicit disk outputs from CatBoost.
- Explicit reversible binary class encoding for external models. Correct positive-label probability column, classification metrics, scientific plots. Fold-specific preprocessing; external models never receive validation/test labels or predictors during .fit. No early stopping, pruning or hidden training validation. Independent test requires explicit confirmation.
- Training-only objective history (RMSE or Log Loss), equal fold mean across common iterations. Not a validation curve and does not establish generalization or overfitting. Full per-fold histories in manifest; native importance methods separately identified (XGBoost gain, LightGBM split count, CatBoost PredictionValuesChange; descriptive only). Existing plot expansion, PNG, report and ZIP export.
- Qt Quick Controls Basic explicitly selected in entry module to support custom delegates on Windows. All nine real Qt smoke gates on Linux passed, no native-style customization warnings in local logs. Windows verification required.
- Tests use a unique project-local .validation directory with explicit pytest --basetemp, cleaned by TemporaryDirectory; no ACL or system Temp changes.
- 18 additional pinned Windows 3.11 x64 wheel files downloaded and SHA-256 hashed; wheel metadata requirements checked under Windows target marker assumptions against full lock. Existing 30 pinned entries unchanged. No GPU dependency in Windows lock. Internet needed for installation; source ZIP does not include wheels.
- Linux Python 3.12.16, Qt 6.8.3, sklearn 1.8.0; actual external library versions above. 133 targeted automated tests, nine real offscreen QML smoke gates, architecture audit, lock syntax PASS. Three mutation tests prove holdout targets do not change training loss or predictions. No full Windows dependency installation or execution in this environment; environment versions for transitive dependencies may differ from Windows.
- No EXE build in this phase. Existing Python source startup retained. No model serialization, early stopping, automated search, calibration, multiclass or multilabel, live cancellation, XAI or full product release. Next S001B-03-D proposed.
