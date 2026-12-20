# HF06-G13 combined physical Windows acceptance (PENDING)

This checklist is not evidence and must never be prefilled PASS. Run once in a fresh
extraction of the verified candidate with the previously prepared HF05/G08 dependency
environment. Do not build over HF04/HF05 or delete backups. Windows x64 Python 3.11.9
and installed versions in the existing Windows lock are required; Torch 2.10.0
is required as in the earlier approved shared runtime. No dependency install/download
is performed by G13. If missing/mismatched, stop and preserve the gate log.
The addon lock is in the source; any environment remediation should use a fresh
environment and previously verified wheels, not mutate the preserved HF05 venv.

## Automated command (PowerShell 5.1)
From the extracted candidate root, after verifying the ZIP digest:
```powershell
& .\ACCEPT_HF06_G13.ps1 -Python 'C:\PATH\TO\PREPARED\Scripts\python.exe' -Build
```
Omit -Build for source-only acceptance. Build only once after success and in a
new isolated output directory; the runner creates time-stamped .validation evidence
and a separate *_BUILD directory. The new native QML XTrust.exe is there under
dist\XTrust. The old Widgets executable and legacy build scripts remain unchanged.
No fabricated physical score. Simulated Qt scale 100/125/150/175/200% is automated,
not equivalent to physical display testing. A failed gate blocks later stages.
Return the produced evidence ZIP and the physical observations below.

## Physical observations (all NOT_RUN until performed)
| ID | Manual gate | Status |
|---|---|---|
| P01 | Launch candidate EXE from the new output folder, confirm G13 title, no console, responsive startup/close | NOT_RUN |
| P02 | Actual Windows 100/125/150/175/200% scaling, resizing 760x650 minimum and real Ultra HD monitor where available; no obstructed controls | NOT_RUN |
| P03 | Dark/Light, TR/EN, wave ON/OFF, CPU/RAM/activity, actual mouse and keyboard navigation | NOT_RUN |
| P04 | Data Hub import, preview/filter, explicit target/feature/group/time/identifier roles and exclusion | NOT_RUN |
| P05 | Preprocessing draft add/reorder/remove/save/import, fit, explicit approval, before/after and lineage, CSV/PNG transport | NOT_RUN |
| P06 | Missing/outliers/encoding, normalization and fitted transform-only unknown-category handling | NOT_RUN |
| P07 | Validation generation/lock, chronological/group isolation, stale pipeline and export guards | NOT_RUN |
| P08 | RO/RU/SMOTE/SMOTENC/ADASYN/class weight appropriate classification cases; group/time restrictions; unchanged evaluation counts | NOT_RUN |
| P09 | Time-series causal lag/rolling/expanding/fill/cyclic; gap protection; retrospective warning | NOT_RUN |
| P10 | Automatic/Smart Guided/Expert: stage only, rerun and approve, language switch preserves current roles | NOT_RUN |
| P11 | Scientific Advisor evidence, provenance receipt/JSON, model comparison/history and stale export rejection | NOT_RUN |
| P12 | Regression/classification, classical/boosting and CNN modes; protocol, charts, run provenance and report/export | NOT_RUN |
| P13 | No regression in previous accepted behavior, no source dataset modification; clean shutdown | NOT_RUN |

Actual hardware, display, Windows version, Python version, EXE SHA-256, candidate
ZIP SHA-256, timestamps, PASS/FAIL/SKIP with reasons, screenshots and logs required.
No product promotion from a source-side or packaged startup smoke alone.
