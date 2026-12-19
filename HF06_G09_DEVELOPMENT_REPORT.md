# X-Trust v1.0.0 PREMIUM FINAL — HF06-G09 Time-Series Preprocessing
Date: 2026-12-20; development candidate, not physical acceptance.

## Baseline
G08 recovery ZIP SHA-256 69d1cbb3ccce17acb70f511099adadcbc6b0d6597dfc1441b7f5c750a0637e79; 515/515 source-manifest entries verified. GitHub G08 parent HEAD fdd0ba94507a4ffa5346aaa6ef4901b513673341, TREE cd5bb446baac0479a1c388b6e938bc1298db8cf7. No prior checkpoint is overwritten.

## Implemented
- Strict ISO 8601 timestamps, timezone consistency, explicit chronological sorting (new CSV only), train-only frequency audit and missing-grid diagnostics.
- Training-only feature resampling preview, epoch-anchored right-closed/right-labeled bins; mean, last observed finite value, sum; original record IDs retained; no target aggregation or empty synthetic bins. Preview capped at 50 bins.
- Lag, rolling mean, sample standard deviation, expanding mean, causal forward fill and cyclical hour/weekday/month sin-cos. History resets at partition and group; current row not used in prior-history statistics. Missing history represented by 0 plus availability indicator; causal fill without history remains missing. UTC for aware calendar values.
- Chronological role guard, no retrospective fill combined with temporal pipeline, no target-derived features, protected role constraints, strict fold-local re-fit and lineage, leak audit and walk/sliding CV. DNN internal validation with these temporal steps blocked rather than silently leaking.
- CNN explicit sliding windows, observation-based horizon, stride, full group-contiguous window/horizon, gap/embargo, finite 3D tensor shapes, raw-membership isolation and matched Sequence Arena windows. Frequency audit for CNN training data; irregular elapsed time not converted to fixed-frequency horizons.
- Existing AURORA interface extended with bilingual temporal transformation controls, sort export, frequency audit and raw training resample preview; no Streamlit; existing model catalog, role and pipeline registry retained.
- Windows PowerShell 5.1 acceptance script delegates to existing source gates and adds temporal QML gate.

## Evidence
- Final pytest: 942 PASS, 1 SKIP, 4 WARNING, exit 0. Four warnings are existing MLP convergence warnings on intentionally short test runs. Targeted final: 36 PASS (temporal / sequence / fitted validation).
- Architecture PASS, Windows lock structural check exit 0.
- Offscreen Qt: base startup PASS; G08 single + Arena PASS; G09 chronological preprocessing + protocol approval + walk-forward model PASS. Nondefault sequence stride/embargo tested through backend Arena.
- Environment Linux, Python 3.12.16, PySide6 6.8.3; exact Windows Python 3.11.9 and native EXE physical gates not run.

## Scope and scientific limitations
Forecast horizons and lag windows are in observation units, not elapsed time. Sorting explicitly exports a new CSV, source untouched; the CSV itself has no added provenance column. Resampling is a separate feature-only diagnostic (not a supervised pipeline step); no automatic target alignment or label interpolation. The existing tabular validation policy requires globally strictly increasing timestamps and non-overlapping related raw predictor/group identities; repeated timestamps within series rejected and cross-series timestamp ties in sorted preview may still require user schema adaptation before training. Stateful temporal fitted/transform-only export is blocked; the portable draft and full prepared partition bundle remain available. No cross-partition historical carryover or recursive multi-step prediction claim. CNN uses raw numeric inputs in its separate existing sequence route, not fitted tabular preprocessing. Full CNN UI smoke did not return a conclusive pass in this session; backend Sequence Arena and existing regression tests passed. Windows physical acceptance remains the unified HF06 gate; next planned development G10.
