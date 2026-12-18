# HF11-C2 — Scientific Dashboard candidate (2026-12-18)

Base: HF11-C1 ZIP SHA-256 c3a55a79d94deb86697e8da136fff3bb34883ee4982ebb5ae213e4479f2454a6.
HF11-A and HF11-B accepted physically by owner; HF11-C1 scientific advisor/report visibility not confirmed; modal presentation rejected.
C2 integrates eight pages in the existing QML main dashboard: Overview, Descriptive, Distributions, Correlation, Outliers, Quality, Smart Advisor, Report. Existing Data Hub and Aurora theme retained.

Full original CSV/TSV snapshot, no mutations or automatic deletions. Sample variance/SD, linear quantiles, IQR and absolute z-score flags, pairwise Pearson/Spearman, histograms, five-number summary, Gaussian KDE, ECDF, normal Q-Q, scatter, heatmap (up to six numeric variables), quality charts, deterministic advisor rules and clipboard report. Chart samples capped at 500, full metric counts are not sampled. KDE may be unavailable for constant data. Matrices capped for performance; selected numeric variables prioritized. Async calculations run on QThread. No inferential p-values or automated interpretation as causal claims. Excel/PDF export and publication-ready figure export remain future work.

Local verification: Python 3.12, Qt/PySide6 6.8.3, Linux offscreen software renderer: 21 targeted tests passed, actual QML science smoke PASS, architecture audit PASS. Windows physical acceptance and performance are pending. This is a candidate, not a release; no GitHub/Drive sync of an accepted checkpoint has been performed.
