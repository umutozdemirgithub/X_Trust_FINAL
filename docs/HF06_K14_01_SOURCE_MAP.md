# HF06-K14-01 / K14-02 foundation — source map
Baseline: exact K13 source commit 8f8b109dafa05ee831fa93dc0641511566247d88,
tree 9885fc9e07b7f24ed2d9e11ad2edec4c77866193, manifest SHA-256
80e95a767b526f01031afb3c766f48c0f569a5fffcc6c5c8e6c6df04db10e751.
User laptop backup receipt reported PASS: 659 source entries, 19,103 distribution
files (1,565,413,360 bytes), EXE SHA-256
4e9d833968846991883303ffe5d671ef29ff4462ee1c64e5966ac39131b586eb.
Runtime inventory only; no deletion. Physical acceptance remains partial.

## Actual integration map
| Area | Existing entry point | K14 integration / risk |
|---|---|---|
| Data Hub | ui/quick.py load/result/explore/exportCsv/publishDataRoles; Studio.qml overview and roles panes; application/data_roles.py | Centralize four tabs; no role duplicates; strict holdout needs import-time partition before raw preview or aggregate exposure. |
| Analysis | quick.py _science_snapshot/analyze/analyzeAdvanced; application/analysis_scope.py training_snapshot; Studio.qml sciencePane | Existing training scope requires current prepared split and approved validation. Preserve it. Separate exploratory scope and provenance; no scientific recommendation based on exposed holdout. Existing UI does not auto-calculate on upload. |
| Preprocessing | quick.py runPrepMode, createValidation, approvePipeline, approveValidation; PipelineRegistry, ProtocolRegistry, LockedProtocol | Existing five tabs; role controls currently shared with prep. No duplicate state. Approval checks fitted identity but currently lacks a blocking scientific audit decision; add backend gate. |
| Audit | scientific_audit.py audit_receipt/training_advice; quick.py scientificAudit/exportScientificAudit | Read-only receipt, explicitly not authorization. Critical advice must become non-bypassable; warnings bound to stable upstream revision (not whole mutable ledger). |
| Selection | quick.py _selection_request/stageModelSelection/selectionProtocol; model_selection.preflight; candidate_registry | Explicit no-fit path exists; legacy run slots still execute and must share gates. CNN and multi-target use independent gateways, must not be overlooked. |
| HPO | quick.py runSearch; application/model_search.py prepare_search/run_search | Preserve actual inner-fold objective. Route SKIPPED separate from failed, bind to staged candidates and approved revision. |
| Training | quick.py trainManualReady/trainSearchWinner; training_studio.py handoff functions; training_receipt | Queue and worker lifecycle exist. Must bind route to approval and reject stale candidates. |
| Final model | final_model.fit_final; quick.py finalCandidates and related slots | Existing outer_train_only model artifact is NOT development-wide refit or one-shot test. Legacy explicit test confirmation is not a persistent one-shot final score. Preserve old tests but migrate exposed gateways under unified policy. |
| Workflow | application/workflow.py; quick.py updateWorkflow/_workflow_start | Current revision ledger remains authority. New read-only navigation projection validates real role/pipeline/protocol snapshots; does not grant scientific authorization, fail-closed until audit gate implemented. |
| Arena/experiments | comparison, provenance, training_receipt; UI arena pages | Validation-only ranking, immutable final-test receipt separate from selection; future stages. |

## Scope and tests
K14-01 characterization and K14-02 first projection only. The projection is not
wired into QML or used for execution yet; no change to K13 runtime behavior.
Eight standard-library unittest tests executed, all PASS. They cover current
roles, real pipeline/protocol registries, busy status, role edits, stale
edit/revert, corrupted partition, and training-only snapshot sentinel.
Python 3.12 Linux environment; pytest, ML dependencies and Qt were unavailable
for full regression. Do not label this as K14 consolidated/Windows accepted.
Next: implement audit-gate policy, integrate projection and exploratory scope,
preserve all legacy engine contracts and run full acceptance after integration.
