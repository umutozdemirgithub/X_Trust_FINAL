# HF06-G13 — consolidation & regression candidate
2026-12-20. Existing source architecture, scientific protocols and checkpoints retained.

## Parent
G12 ZIP SHA-256 82175a4ebba9d495f6b5b2df6be0683efdf8f9c8cb45f1a8677c1afea8a6a984,
608/608 manifest entries; HEAD bd2d9231b42c9c42164839fb25aaafa2f396e62a,
TREE d8377498e690a1a295edafe69b801d6c7a83e81b, 609 GitHub blobs.
No previous backup overwritten.

## Fixes
- Native startup smoke previously required G11 title in G12; baseline G12 failed.
  Single release candidate value is now exposed to QML and startup validation.
  The new startup report checks required objects, initial workflow state, visibility,
  size and simulated pixel ratio. Startup matrix supports both source and EXE.
- Old QML tests used obsolete preprocessing method indices or trained without a current
  approved validation protocol. Repaired current-QML smoke scripts use stable method
  keys or the actual approval buttons and locked settings, including seed. Existing
  science gates unchanged; no loosening to achieve PASS.
- Unified acceptance runner validates source manifest and unmanifested source files,
  architecture, lock, environment, backend regression, 5 simulated scale startups,
  18 actual QML scripts, and optionally a new native Windows build + startup + build
  manifest. Logs/exit/status are hashed and reviewed against exact input manifest.
  Failure stops later gates; evidence cannot claim physical acceptance.
- Windows gate is strict Python 3.11.9 x64 and exact installed versions from the existing
  Windows lock, Torch 2.10.0 base version and pip check. No automatic dependency
  installation, cleanup, download or overwrite. Optional native QML PyInstaller
  build is fresh; legacy Widgets build not promoted. Windows wheel bytes and actual
  Windows/EXE behavior remain unverified in Linux. New build route is prepared, not tested.
- Physical checklist separates simulated scale checks from real Windows DPI, human review
  and final product acceptance. No invented 9.8/10 score.

## Final verified source gate
- Linux Python 3.12.16 / PySide6 6.8.3. 963 PASS, 1 SKIP, 4 WARNING, exit 0. Skip explicitly requires a Windows kernel; warnings are existing short-run MLP convergence warnings. Six new acceptance-contract tests passed.
- Unified runner: 24/24 stages PASS, including all 18 actual Qt/QML scenarios, backend regression, source, architecture, Windows lock syntax, runtime environment, and 5/5 simulated startup scale factors (1.0, 1.25, 1.5, 1.75, 2.0). No Windows build stage was requested or run.
- Repaired legacy tests: preprocessing, advanced preprocessing, fitted validation, chart, single model, advanced model, boosting, comparison. Existing feature selection, combo interaction, G08/G09/G10/G11/G12 and CNN tests all passed.
- Source acceptance evidence is embedded inside this consolidated ZIP. The evidence archive's input manifest is preserved separately because adding the evidence and updating this report/PROJECT_STATE necessarily changes the delivered manifest. All executable/test code bytes in the delivered package match the tested input manifest; only these documentation files and new evidence differ. Evidence review against the input manifest passed; final ZIP independently verified against its own manifest.
- Actual G08 final count was 936 PASS (see original G08 evidence), then G09 942, G10 947, G11 951, G12 957 and G13 963. No Windows/EXE or physical visual acceptance claim; 9.8/10 quality target not yet independently rated.
- User's original plan proceeds to HF06 H–U after G13; the full historical phase definitions must be preserved and confirmed before beginning the next phase. Combined HF06 physical acceptance still pending; use the provided optional acceptance command when that gate is requested.
