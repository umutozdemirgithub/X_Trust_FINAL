# HF06-K14-06 — Tabular scientific approval integration (development checkpoint)
Parent GitHub commit: efb3fa55dc69591670646216bc1f0fbf5031e7c4.
K13 Windows baseline and recovery archives are untouched.

Implemented:
- Validation Lab shows an independent assessment after fitted-pipeline and validation approval. BLOCKER cannot be waived; WARNING requires a reason. Assessment and decision JSON may be exported without overwriting an existing file.
- Explicit tabular gates on manual READY registration, legacy single-model and comparison execution, search, manual/search training handoff, and final-model refit. Each gateway reconstructs authoritative evidence; UI state alone is not authorization.
- UI status is revision-bound; model screen offers return to approval. Tabular model execution controls and HPO/AutoML navigation are disabled until current approval. Catalog browsing remains available for separate sequence/multi-target protocols.
- Audit receipt is attached to tabular run provenance; standalone export is available. Manual training completion now retains its run receipt in the provenance ledger. Persisting and binding approval into every exported training/final-model artifact is still pending.
- Legacy Qt smoke fixtures explicitly assess and approve their synthetic study; scientific-audit smoke exercises the actual QML controls and refusal before approval.

Verification: 25 K14 unittest cases passed (23 previous scientific/navigation/scope cases plus 2 new static wiring cases); real Qt bridge fixture skipped because PySide6 is absent. 9 prior workflow-state tests passed. Python compileall, architecture audit and QML JavaScript logic smoke passed. This is Linux/Python 3.12, not Windows/Python 3.11.9 acceptance. Full regression, real QML execution, and Windows EXE not run. Do not infer physical acceptance.

Open: separate CNN/multi-target audit authorization, confirmatory import isolation, warning persistence into training/final artifacts, final-test one-shot lifecycle, HPO bypass workflow and remaining K14 roadmap, full regression/QML/Windows validation. Existing sequence and multi-target routes are intentionally not granted tabular audit authority. No final ZIP or release claim.
