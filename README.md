# X-Trust FINAL — S001B-03-C candidate

Latest: PROJECT_STATE.md, S001B_03_C_STATUS.md, S001B_03_C_ACCEPTANCE_TR.md. Windows Python 3.11 x64: INSTALL.bat, TEST_S001B_03_C.bat, START_QML.bat. Older notes below are historical.

# X-Trust FINAL — S001B-02-C candidate

Latest: PROJECT_STATE.md, S001B_02_C_STATUS.md, S001B_02_C_ACCEPTANCE_TR.md. Windows: INSTALL.bat, TEST_S001B_02_C.bat, START_QML.bat. Earlier notes below are historical.

# X-Trust FINAL — S001B-02-B candidate

Latest: PROJECT_STATE.md, S001B_02_B_STATUS.md, S001B_02_B_ACCEPTANCE_TR.md. Windows: INSTALL.bat, TEST_S001B_02_B.bat, START_QML.bat. Earlier notes below are historical.

# X-Trust FINAL — S001B-02-A candidate

Latest status: see PROJECT_STATE.md, S001B_02_A_STATUS.md, S001B_02_A_ACCEPTANCE_TR.md. Windows: INSTALL.bat, TEST_S001B_02_A.bat, START_QML.bat. The following notes are historical; earlier pending items may have been superseded.

# S001A partial foundation — NOT ACCEPTED
Python 3.11 x64 recommended. Install PySide6==6.8.3 and pytest in a clean venv. Run with PYTHONPATH=src and python -m xtrust.ui.main. Qt and Windows not tested. No scientific modules implemented. This is not the complete candidate. Dependency hashes, worker, checkpoint automation, packaging and physical acceptance remain pending.

Recovery: `RESUME_PROJECT.bat REMOTE NEW_DIRECTORY CHECKPOINT_JSON ARTIFACT_DIRECTORY`.
Rollback uses the same non-destructive restore procedure with an older verified checkpoint.
Existing destinations are refused; failed clones may remain for diagnosis and must not be used.
INSTALL.bat requires Python 3.11 and network access; dependency hashes are not locked yet.
Windows batch files are not physically tested. Remote publication is not implemented here.

Task controller: single active asynchronous task, cooperative cancellation and explicit shutdown. Qt integration, process-tree termination and Windows acceptance remain pending.

Qt task panel: main-thread polling, indeterminate progress, cancellation and deferred close. Qt smoke test requires PySide6; Windows frozen diagnostics output not validated.

Resource telemetry: nonblocking system-wide CPU/RAM sampling; no hard limits or process-tree guarantees. Qt runtime pending.

Resource limits: optional sampled aggregate RSS limit; not a hard OS quota. POSIX process-group cleanup and best-effort psutil descendant cleanup; Windows Job Object containment and CPU limits remain pending. Windows and Qt acceptance not run.

CPU policy: optional sampled cumulative user+system CPU seconds across observed processes. Short-lived unobserved descendants may escape accounting; not a hard CPU quota. Windows Job Objects remain unimplemented. Initial sleep test with 0.2 s budget failed; revised to 1 s to allow interpreter startup overhead.

CPU HF01: controlled CPU fixtures use Python -S to exclude environment-specific site initialization. Production CPU accounting is unchanged and includes startup. This is a test-fixture correction, not a hard quota implementation. Qt skipped; Windows not accepted.

Windows Job Object primitive added; not integrated into worker. Windows runtime test pending. Assignment after launch is not race-free.

Windows gate candidate: trusted isolated Python helper waits for a release byte after Job Object assignment. Frozen executable launch is explicitly blocked pending native launcher support. Windows runtime acceptance remains pending.

Frozen helper candidate: source protocol tests passed; Windows build and job assignment NOT RUN. Helper uses a console onefile bootloader; actual Windows process tree and startup resource use require acceptance.

S001A PREMIUM partial: bilingual navigation, theme tokens and Advisor placeholder. Task status localization and Qt runtime acceptance remain pending.

Locale update: all workflow state labels and task status messages translated; 75 passed, 2 skipped. Qt and Windows runtime remain unverified.

Dependency gate: INSTALL.bat now refuses missing or malformed requirements-win311.lock. No real wheel hashes are available in this environment; the lock must be resolved and verified on Windows Python 3.11 before installation. The syntax checker is not a dependency resolver. Tests use synthetic hashes only. Source launch uses PYTHONPATH=src; no editable installation is required.

Architecture audit: static import checks and presentation-facing runtime facade. QUALITY.bat fails if Ruff, Black or Mypy are unavailable; these tools have not been executed successfully here. Dynamic imports and deeper dependency inversion remain outside this audit. Windows and Qt acceptance remain pending.

Sync candidate: compares independently supplied remote metadata with local Git and artifact identities. Does not upload or authenticate remote metadata; IDENTITIES_MATCH is not acceptance.

Acceptance preparation: PREPARE_LOCK.bat resolves Windows x64 Python 3.11 wheels from PyPI and generates a candidate hash lock. Review provenance before promotion. Real resolution and Windows acceptance NOT RUN. 94 tests passed, 2 skipped.

Windows automated evidence: after reviewing and promoting the candidate dependency lock, run `ACCEPT_WINDOWS.bat C:\path\evidence.zip`. Automated PASS is not independent acceptance.
