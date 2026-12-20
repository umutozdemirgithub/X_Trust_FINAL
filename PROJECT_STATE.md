# PROJECT STATE — X-Trust FINAL
- S000 v1.1 unchanged.
- Accepted S001B-03-C checkpoint: 4a0d58ac54b9e9d808254fa89a935f4164b4915c; branch phase/s001b-03-c.
- S001B-03-D candidate: MLP, multiclass, numeric multi-target exploratory holdout, JSON report. Windows and physical acceptance pending; no promotion.
- Multi-target random holdout is not suitable for grouped or temporal data. PyTorch architectures remain future work.

## Current development checkpoint: S001B-03-E02-HF05-CANDIDATE
E01-HF02 physical acceptance reported PASS by the user; E02-HF03 combo checks PASS; HF04 evidence/patch chain preceded HF05.
HF05 incorporates separate Data Roles / Model Selection / Training, workflow freshness and reporting traceability.
HF05 is a Windows acceptance candidate, not a frozen checkpoint. Source-side checks described in E02_HF05_STATUS.md; Windows full automation and physical acceptance pending.

## Current development checkpoint: HF06-G08-CANDIDATE (2026-12-20)
G07 HF09M verified baseline (HEAD 521a55b7b17ebcc9648c925f5d0dcc6fe317eb33). G08 reconstructed from that baseline; no prior G08 source was recovered.
G08 backend and Linux offscreen QML gates passed; Windows 3.11.9/EXE and physical acceptance remain pending. See HF06_G08_DEVELOPMENT_REPORT.md and evidence/HF06_G08_*.
Next development phase: G09 Time-Series Preprocessing, only after preserving this candidate. Do not mark HF06 physically accepted.

## Current development checkpoint: HF06-G09-TIME-SERIES-CANDIDATE (2026-12-20)
Verified parent G08 recovery candidate HEAD fdd0ba94507a4ffa5346aaa6ef4901b513673341, TREE cd5bb446baac0479a1c388b6e938bc1298db8cf7, ZIP SHA-256 69d1cbb3ccce17acb70f511099adadcbc6b0d6597dfc1441b7f5c750a0637e79.
G09 source gates: 942 passed, 1 skipped, 4 warnings, exit 0; G09 Qt offscreen temporal + walk and G08 model + arena pass. See HF06_G09_DEVELOPMENT_REPORT.md. Physical Windows/EXE remains pending. Next G10 Automatic / Smart Guided / Expert.

## Current development checkpoint: HF06-G10-MODES-CANDIDATE (2026-12-20)
Verified parent G09 HEAD a0a8f2be282105d63996fb8f39409cec56786fdd, TREE 35e19eaab05fc1362bbe810cf8749823d1cb36f5; ZIP SHA-256 994541a02792203990292da737949de2e43ee5aaf3fdbb381ff8bb0e057c21ac, 530/530 source manifest verified. G10 consolidated mode policy and Qt decision flow, explicit pipeline approval, conditional CV reporting, mode provenance and restored CNN runtime smoke. See HF06_G10_DEVELOPMENT_REPORT.md. Physical Windows/EXE acceptance remains pending. Next G11 AURORA Preprocessing Studio.

## Current development checkpoint: HF06-G11-AURORA-STUDIO-CANDIDATE (2026-12-20)
Verified G10 parent HEAD 8a8c67dc46328a36109c5e85aeef3f1f7a130386, TREE 6638dd1c39acae9f9bb49fa567966637bbabb91e; ZIP SHA-256 48f260ff33366269102cf7b13035ddc1134e87f495b1844f2b3a94ff38377d1a, 549/549 manifest entries.
G11 source lineage, paired train-only audit/plots/export, searchable ordered editor, mode/approval visibility and draft fidelity. Backend 951 PASS, 1 SKIP, 4 WARNING; Qt gates passed. See HF06_G11_DEVELOPMENT_REPORT.md. Physical Windows/EXE remains pending. Next G12 Scientific Advisor & Provenance.

## Current development checkpoint: HF06-G12-SCIENTIFIC-ADVISOR-PROVENANCE-CANDIDATE (2026-12-20)
Verified G11 HEAD 9e7569c1feb8382628cb81aad3c431086d3856a3, TREE 487aa07efcbce8ac0f494cbcea1e2e9d221b2f73, ZIP SHA-256 c790c0d86bce7a5553016cfcaf449376c57669d4685b6b66731ffff4c233311a; 574/574 source manifest.
Training-only scientific advice, current run ledger, explicit artifact and runtime provenance, advanced report provenance, stale export guard and read-only audit JSON. Regression 957 PASS, 1 SKIP, 4 WARNING. See HF06_G12_DEVELOPMENT_REPORT.md. Physical Windows/EXE remains pending. Next G13 Consolidation & Regression.

## Current development checkpoint: HF06-G13-CONSOLIDATED-CANDIDATE (2026-12-20)
Verified G12 HEAD bd2d9231b42c9c42164839fb25aaafa2f396e62a, TREE d8377498e690a1a295edafe69b801d6c7a83e81b; ZIP SHA-256 82175a4ebba9d495f6b5b2df6be0683efdf8f9c8cb45f1a8677c1afea8a6a984, 608/608 manifest and 609/609 Git blobs.
G13 consolidated: 963 PASS, 1 SKIP (Windows kernel), 4 WARNING, exit 0; 24/24 unified source gates, 18/18 QML scenarios, 5/5 simulated Qt startup scales. Fixed stale packaged release identity and repaired obsolete smoke configurations without loosening scientific gates. See HF06_G13_DEVELOPMENT_REPORT.md, HF06_G13_PHYSICAL_CHECKLIST.md and evidence/HF06_G13_*.
HF06-G source development complete; combined physical Windows/EXE acceptance NOT_RUN; remaining HF06 H–U development as originally specified. Do not mark product accepted.

## Current development checkpoint: HF06-H-CANDIDATE (2026-12-20)
Verified G13 source parent 33f55c61b687996d15633918588ff193e537829a / TREE 5638b28ee8aeb275b1f17c896a0d52634fb601ba; ZIP d955e17887328ecfaa2a2b75858748070ad973564e42cdd661986cb12bb958b3.
Unified candidate metadata and lifecycle integrated with existing model, comparison, CNN/Sequence Arena and multi-target workers, separate validity and Arena roles. HPO/AutoML producer contracts only, no search implementation. See HF06_H_DEVELOPMENT_REPORT.md. Windows acceptance remains pending. Next HF06-I Model Selection.
HF06-H definitive gate: 986 PASS, 1 SKIP, 4 WARNING, exit 0; 25/25 unified gates, 19/19 Qt/QML and 5/5 simulated scales. Physical Windows/EXE NOT_RUN. Evidence and tested manifest embedded.

## Current development checkpoint: HF06-I-CANDIDATE (2026-12-20)
HF06-H verified baseline HEAD 1095b3b8b26e9365071c93c49f3c07c9f14c9d3e / TREE 890e050703418ae71c12aae2a6d67a913e766b70; ZIP 6cd4f9f507f26e8baed125915eca9224a55e4f2337f2148a33d89444921c43db.
Professional model discovery, filtered single/multi selection, train-only preflight, explicit READY stage and exact candidate handoff. See HF06_I_DEVELOPMENT_REPORT.md. Next HF06-J HPO/AutoML. Physical Windows/EXE remains NOT_RUN.
HF06-I definitive gate: 1007 PASS, 1 SKIP, 4 WARNING, exit 0; 25/25 unified gates, 19/19 Qt/QML and 5/5 simulated scales. Physical Windows/EXE NOT_RUN. Evidence and tested manifest embedded.

## Current development checkpoint: HF06-J-CANDIDATE (2026-12-20)
HF06-I verified parent 832fe50bebf0d87acc3144a19b630a3d14ce57d0 / TREE c1084c02f8e81d0c92dfe1876db685927d45ff48; ZIP 5abb505c262e6d53f26542372fda22294564ddc9e175f3d3c52f4a343d70eb33.
Offline bounded Grid, Random and Gaussian-process Bayesian HPO and AutoML on approved outer-training CV. Full-fold objectives, pruning/patience/cancellation controls, trial receipt registry, AURORA native UI. No outer validation/test fit or scoring, no Arena champion assignment or persisted fitted models. See HF06_J_DEVELOPMENT_REPORT.md. Next HF06-K Training Studio. Physical Windows/EXE NOT_RUN.
HF06-J definitive gate: 1033 PASS, 1 SKIP, 4 WARNING, exit 0; 26/26 unified gates, 20/20 Qt/QML and 5/5 simulated scales. Physical Windows/EXE NOT_RUN. Evidence and tested manifest embedded.


## HF06-K candidate
# HF06-K consolidated candidate

Grouped Linux backend regression: 1098 passed, 2 skipped, 0 failed; eight processes, all exit 0. Skips: PySide6 unavailable and Windows kernel required. Grouped collection may differ from single-process collection; not reconciled at node level. Windows EXE, Qt runtime and physical acceptance NOT RUN. GitHub/Drive synchronization pending. Earlier J evidence retained as historical, not K acceptance.
