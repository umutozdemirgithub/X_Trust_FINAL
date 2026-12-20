"""Experimental Qt Quick presentation; existing Widgets entry remains available."""
import sys
import re
import json
import psutil
from pathlib import Path
from PySide6.QtCore import QStandardPaths, QObject, Property, Signal, Slot, QUrl, QTimer, QThread
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

# Explicit non-native style supports the custom AURORA control delegates on Windows.
QQuickStyle.setStyle("Basic")
from xtrust.ui.data_hub import ProfileThread
from xtrust.ui.chart_export import write_chart_png


from xtrust.application.explorer import Explorer
from xtrust.application.workflow import Workflow, CHANNELS
from xtrust.application.workflow_audit_gate import WorkflowAuditGate
from xtrust.application.data_roles import DataRoleRegistry
from xtrust.application.provenance import make_provenance, chart_provenance
from xtrust.application.scientific_audit import audit_receipt, export_receipt, attach_artifact, runtime_identity
from xtrust.application.unified_catalog import unified_specs
from xtrust.application.model_selection import ManualSelection, preflight as selection_preflight, locked_selection_protocol, catalog_metadata
from xtrust.application.model_search import prepare_search, run_search, preset as search_preset, objectives as search_objectives, export_search, SearchCancelled
from xtrust.application.training_gateway import run_approved_queue, run_approved_search
from xtrust.application.training_studio import prepare_search_handoff, run_search_handoff, prepare_manual_handoff, begin_manual_handoff, finish_manual_handoff, fail_manual_handoff, run_queue
from xtrust.application.training_receipt import make_receipt
from xtrust.application.training_report import export_training_report
from xtrust.application.candidate_registry import CandidateRegistry, CHANNELS as CANDIDATE_CHANNELS
from xtrust.application.comparison import compare, METRICS
from xtrust.application.comparison_export import export_comparison
from xtrust.application.multioutput import export_holdout_report
from xtrust.application.multioutput_gateway import assess_holdout, csv_records, run_approved_csv
from xtrust.application.scientific import report
from xtrust.application.analysis_scope import training_snapshot, exploratory_snapshot, split_training_snapshot
from xtrust.application.advanced_analysis import advanced_json


from xtrust.application.dashboard import dashboard, report_text
from xtrust.application.model_training import run_selected_experiment, overview, export_experiment, report_text as model_report, model_specs
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.locked_protocol import LockedProtocol, ProtocolRegistry, training_plan, save_protocol
from xtrust.application.preprocessing_studio import comparison as studio_comparison, export_comparison as studio_export
from xtrust.application.preprocessing import prepare, preview as prep_preview, export_bundle, save_plan, load_plan, save_fitted, transform_to_csv, plan_validation, export_validation, temporal_resample_preview, export_temporal_sorted, PREPROCESSING_MODES, mode_report, stage_mode_draft


class ScienceThread(QThread):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, explorer, profile, a, b, parent):
        super().__init__(parent)
        self.args = (explorer, profile, a, b)

    def run(self):
        try:
            self.ready.emit(dashboard(*self.args))
        except (ValueError, ArithmeticError, TypeError) as exc:
            self.failed.emit(str(exc))


class PrepThread(QThread):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, args, parent, identifier=-1, workflow_mode="expert", receipt=None, history=()):
        super().__init__(parent)
        self.args = args
        self.identifier = identifier
        self.workflow_mode = workflow_mode
        self.receipt = receipt
        self.history = list(history)

    def run(self):
        try:
            result=prepare(*self.args, identifier_column=self.identifier)
            report=mode_report(self.args[0],result)
            if any(d["training_ids_sha256"]!=report["training_ids_sha256"] or d["basis_sha256"]!=report["basis_sha256"] for d in self.history):
                raise ValueError("Recommendation membership or roles changed; regenerate advice on the new split")
            result.manifest["preprocessing_mode"]={"mode":self.workflow_mode,"decision":self.receipt,
                "decisions":self.history,"manual_or_imported":not self.history,"approval_required":True}
            result.manifest["mode_report"]=report
            self.ready.emit(result)
        except (ValueError, ArithmeticError, TypeError, KeyError) as exc:
            self.failed.emit(str(exc))


class LabThread(QThread):
    ready=Signal(object)
    failed=Signal(str)
    progress=Signal(int,int,str)
    lifecycle=Signal(object)
    def __init__(self,task,args,parent):
        super().__init__(parent);self.task=task;self.args=args
    def run(self):
        try:
            if self.task is compare:
                self.ready.emit(self.task(*self.args[:-2], protocol=self.args[-2], feature_context=self.args[-1], progress=self.progress.emit, cancelled=self.isInterruptionRequested))
            elif self.task in (run_search_handoff, run_queue, run_approved_queue, run_approved_search):
                self.ready.emit(self.task(*self.args, lifecycle=self.lifecycle.emit, cancelled=self.isInterruptionRequested))
            elif self.task is run_search:
                self.ready.emit(self.task(*self.args, progress=self.progress.emit, cancelled=self.isInterruptionRequested))
            else:self.ready.emit(self.task(*self.args))
        except (ValueError,ArithmeticError,TypeError,KeyError,OSError,IndexError,RecursionError,ImportError,RuntimeError) as exc:self.failed.emit(str(exc))


from xtrust.application.sequence_training import normalize_ui_features, validate_sequence_roles
from xtrust.application.sequence_audit import assess as assess_sequence
from xtrust.application.sequence_gateway import run_approved_sequence
from functools import partial
from xtrust.application.sequence_training import sequence_specs


RELEASE_CANDIDATE = "HF06-K13-CANDIDATE"


class Bridge(QObject):
    trainingChanged = Signal()
    workflowChanged = Signal()
    searchChanged = Signal()
    cnnChanged = Signal()
    changed = Signal()
    telemetryChanged = Signal()
    scienceChanged = Signal()
    prepChanged = Signal()
    modelChanged = Signal()

    def __init__(self):
        super().__init__()
        self.workflow = Workflow()
        self.workflow_audit = WorkflowAuditGate()
        self._audit_approved_stamp = None
        self.candidate_registry = CandidateRegistry()
        self.manual_selection = ManualSelection()
        self.role_registry = DataRoleRegistry(self.workflow)
        self.protocol_registry = ProtocolRegistry(self.workflow)
        self.pipeline_registry = PipelineRegistry()
        self.provenance = {}
        self.model_revisions = {}
        self.lab_channel = None
        self.comparison_cancel_requested = False
        self.cnn_worker = None
        self.cnn_result = {}
        self.cnn_error = ""
        self.worker = None
        self.science_worker = None
        self.prep_worker = None
        self.lab_worker = None
        self.model_worker = None
        self.training_worker = None
        self.training_ticket = None
        self.training_channel = "search"
        self.independent_result = {}
        self.training_receipt = None
        self.training_event = {}
        self.training_history = []
        self.training_curves = {}
        self.training_error = ""
        self.search_worker = None
        self.search_report = {}
        self.search_error = ""
        self.search_progress = {}
        self.search_cancel_requested = False
        self.model_result = None
        self.model_summary = {}
        self.model_history = []
        self.model_error = ""
        self.lab_message = {}
        self.validation_plan = None
        self.prep_result = None
        self.prep_error = ""
        self.science_data = {}
        self.analysis_preview_data = {}
        self._split_attempted = False
        self.science_error = ""
        self.data = {}
        self.explorer = None
        self.message = ''
        self.percent = 0
        self.running = False
        self.name = ''
        self.metrics = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sample)
        psutil.cpu_percent(None)
        self.timer.start(1000)

    @Property(str, constant=True)
    def releaseCandidate(self):
        return RELEASE_CANDIDATE

    @Property("QVariantMap", notify=workflowChanged)
    def workflowStatus(self):
        return self.workflow.snapshot()

    @Slot(str, str)
    def updateWorkflow(self, channel, config):
        if channel in CHANNELS and self.workflow.update(channel, config):
            if channel == "prep": self.pipeline_registry.invalidate()
            self.workflowChanged.emit()

    @Slot(str, int, "QVariantList", int, int, int)
    def publishDataRoles(self, dataset_id, target, features, timestamp, group, identifier):
        if not dataset_id or dataset_id != self.data.get("sha256"):
            changed = self.role_registry.clear()
        else:
            # QVariantList marshals JavaScript numbers as floats; accept exact integers only.
            if any(type(v) not in (int,float) or not float(v).is_integer() for v in features):
                changed = self.role_registry.clear()
            else:
                changed = self.role_registry.publish_draft(dataset_id, self.data["columns"], target, [int(v) for v in features], timestamp, group, identifier)
        if changed:
            self.pipeline_registry.invalidate()
            self.workflowChanged.emit()

    @Property("QVariantMap", notify=workflowChanged)
    def workflowRunIds(self):
        return {channel: record["run_id"] for channel, record in self.provenance.items()}

    @Property("QVariantList", notify=workflowChanged)
    def modelCandidates(self):
        return self.candidate_registry.snapshot(self.workflow)

    @Slot(bool, result=str)
    def exportCandidates(self, turkish):
        if self._any_busy() or not self.modelCandidates:
            return ""
        path, _ = QFileDialog.getSaveFileName(None, "Aday kaydını kaydet" if turkish else "Save candidate registry",
                                              "XTRUST_CANDIDATES.json", "JSON (*.json)")
        if not path:
            return ""
        try:
            self.candidate_registry.export(self.workflow, path)
        except (ValueError, TypeError, OSError) as exc:
            return str(exc)
        return "Aday kaydı kaydedildi" if turkish else "Candidate registry saved"

    def _make_run(self, channel, configuration):
        upstream = self.provenance.get("prep", {}).get("run_id") if channel in ("model", "comparison", "validation", "science", "search") else None
        run = {**make_provenance(channel, self.data["sha256"], configuration, upstream), "runtime": runtime_identity()}
        if channel in ("model", "comparison", "search"):
            run["scientific_audit_approval"] = self._require_workflow_audit().receipt
        return run

    def _workflow_start(self, channel, configuration):
        run = self._make_run(channel, configuration)
        if channel in CANDIDATE_CHANNELS:
            staged = self.manual_selection.take(run, self.candidate_registry, self.workflow)
            if staged is not None:
                run = staged
            else:
                run["candidate_ids"] = self.candidate_registry.register_draft(run, self.workflow)
            self.provenance[channel] = run
            try:
                if staged is None:
                    self.candidate_registry.ready(run, self.workflow)
                self.candidate_registry.queue(run, self.workflow)
                self.workflow.start(channel)
                self.candidate_registry.start(run, self.workflow)
            except (ValueError, RuntimeError):
                self.candidate_registry.fail(run["run_id"])
                self.workflow.fail(channel)
                raise
        else:
            self.workflow.start(channel)
        self.provenance[channel] = run
        self.workflowChanged.emit()

    def _candidate_complete(self, channel, artifact):
        if channel in CANDIDATE_CHANNELS:
            self.candidate_registry.finish(self.provenance[channel], artifact)

    def _workflow_complete(self, channel):
        revision = self.workflow.complete(channel)
        self.workflowChanged.emit()
        return revision

    def _workflow_fail(self, channel, cancelled=False):
        if channel in CANDIDATE_CHANNELS and channel in self.provenance:
            self.candidate_registry.fail(self.provenance[channel]["run_id"], cancelled)
        self.workflow.fail(channel, cancelled)
        self.workflowChanged.emit()

    def _any_busy(self):
        return bool(self.running or self.cnn_worker or self.science_worker or
                    self.prep_worker or self.lab_worker or self.model_worker or self.search_worker or self.training_worker)

    @Property(bool, notify=cnnChanged)
    def cnnBusy(self):
        return self.cnn_worker is not None

    @Property(str, notify=cnnChanged)
    def cnnReport(self):
        return self.cnn_error or (json.dumps(self.cnn_result, ensure_ascii=False, indent=2) if self.cnn_result else "")

    @Property("QVariantList", notify=cnnChanged)
    def cnnRanking(self):
        from xtrust.application.sequence_training import arena_summary
        return arena_summary(self.cnn_result)

    @Property("QVariantList", notify=cnnChanged)
    def cnnPredictions(self):
        from xtrust.application.sequence_training import prediction_series
        return prediction_series(self.cnn_result)

    @Slot(result=str)
    def exportArenaCSV(self):
        from xtrust.application.sequence_training import arena_csv
        if self._any_busy() or not self.workflow.current("cnn") or not self.cnnRanking:
            return "No Arena results"
        path, _ = QFileDialog.getSaveFileName(None, "Arena predictions", "arena_predictions.csv", "CSV (*.csv)")
        if not path:
            return "Cancelled"
        try:
            payload = arena_csv(self.cnn_result).encode("utf-8-sig")
            with Path(path).open("xb") as stream:stream.write(payload)
            return path
        except (OSError, ValueError) as exc:
            return str(exc)

    @Property("QVariantList", notify=cnnChanged)
    def cnnFolds(self):
        return self.cnn_result.get("folds", [])

    @Slot(result=str)
    def exportCNN(self):
        if self._any_busy() or not self.workflow.current("cnn") or not self.cnn_result:
            return ""
        path, _ = QFileDialog.getSaveFileName(None, "CNN experiment", "cnn_experiment.json", "JSON (*.json)")
        if not path:
            return ""
        try:
            payload = json.dumps(self.cnn_result, ensure_ascii=False, indent=2, allow_nan=False)
            with Path(path).open("x", encoding="utf-8") as stream:stream.write(payload)
        except (OSError, ValueError) as exc:
            return str(exc)
        return path

    @Slot(str, result="QVariantList")
    def cnnSpecs(self, task):
        return sequence_specs(task)[0]["parameters"]

    @Slot(str,int,"QVariantList",int,int,"QVariantMap",int,bool,int,int,result="QVariantMap")
    def assessCNN(self, task, target, features, time, group, values, seed, arena, train_pct, val_pct):
        if not self.explorer or self._any_busy():
            return {"error": "Dataset unavailable or busy"}
        try:
            features = normalize_ui_features(features, len(self.data["columns"]))
            self.role_registry.require_cnn(self.data["sha256"], target, features, time, group)
            return assess_sequence(self.explorer.records, self.data["columns"], task, target, features, time, group, dict(values), seed, arena, train_pct, val_pct)
        except (ValueError, TypeError, RuntimeError, KeyError) as exc:
            return {"error": str(exc)}

    @Slot(str,int,"QVariantList",int,int,"QVariantMap",int,bool,int,int)
    @Slot(str,int,"QVariantList",int,int,"QVariantMap",int,bool,int,int,str,str)
    def runCNN(self, task, target, features, time, group, values, seed, arena, train_pct, val_pct, assessment_id="", reason=""):
        if not self.explorer or self._any_busy():
            return
        self.cnn_result = {}; self.cnn_error = ""
        try:
            self._require_open_holdout()
            features = normalize_ui_features(features, len(self.data["columns"]))
            validate_sequence_roles(target, features, time, group, len(self.data["columns"]))
            roles = self.role_registry.require_cnn(self.data["sha256"], target, features, time, group)
        except (ValueError, TypeError) as exc:
            self._cnn_failed(str(exc))
            return
        self.cnn_worker = LabThread(partial(run_approved_sequence, assessment_id=assessment_id, reason=reason), (self.explorer.records, self.data["columns"], task, target, list(features), time, group, dict(values), seed, arena, train_pct, val_pct), self)
        try:
            self._workflow_start("cnn", dict(role_identity=roles.identity,task=task,target=target,features=list(features),timestamp=time,group=group,parameters=dict(values),seed=seed,arena=arena,train_pct=train_pct,validation_pct=val_pct))
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.cnn_worker.deleteLater(); self.cnn_worker=None
            self._cnn_failed(str(exc))
            return
        self.cnn_worker.ready.connect(self._cnn_ready)
        self.cnn_worker.failed.connect(self._cnn_failed)
        self.cnn_worker.finished.connect(self._cnn_finished)
        self.cnnChanged.emit(); self.prepChanged.emit(); self.cnn_worker.start()

    @Slot(object)
    def _cnn_ready(self, result):
        try:
            self.cnn_result = json.loads(json.dumps(result, default=lambda v: v.tolist(), allow_nan=False))
        except (ValueError, TypeError, AttributeError) as exc:
            self._cnn_failed(str(exc))
            return
        try:
            self.provenance["cnn"] = attach_artifact(self.provenance["cnn"], self.cnn_result, "sequence_report")
            self._candidate_complete("cnn", self.cnn_result)
        except (ValueError, TypeError, KeyError) as exc:
            self.cnn_result = {}; self._cnn_failed(str(exc)); return
        self.cnn_result["provenance"] = self.provenance["cnn"]
        self._workflow_complete("cnn")
        self.cnnChanged.emit()

    @Slot(str)
    def _cnn_failed(self, error):
        self._workflow_fail("cnn")
        self.cnn_error = error; self.cnnChanged.emit()

    @Slot()
    def _cnn_finished(self):
        if self.workflow.status("cnn") == "RUNNING":
            self._cnn_failed("CNN worker exited without a result or error signal")
        self.cnn_worker.deleteLater(); self.cnn_worker = None; self.cnnChanged.emit(); self.prepChanged.emit()

    @Slot()
    def sample(self):
        try:
            self.metrics = dict(cpu=psutil.cpu_percent(None), ram=psutil.virtual_memory().percent, app=round(psutil.Process().memory_info().rss / 1048576, 1))
        except (OSError, psutil.Error):
            self.metrics = {}
        self.telemetryChanged.emit()

    @Property('QVariantMap', notify=telemetryChanged)
    def telemetry(self):
        return self.metrics

    @Slot(str)
    def copyText(self, text):
        QApplication.clipboard().setText(text)

    @Slot(str, str, bool, str, str, str, result=str)
    def saveWorkflowChart(self, data_url, heading, turkish, channel, run_id, descriptor):
        if not self._chart_current(channel, run_id):
            return "Eski sonuç: yeniden çalıştırın." if turkish else "Stale result: rerun first."
        try:
            metadata = chart_provenance(self.provenance[channel], heading, descriptor)
        except (ValueError, TypeError):
            return "Geçersiz grafik." if turkish else "Invalid chart."
        return self._save_chart(data_url, heading, turkish, metadata, channel, run_id)

    def _chart_current(self, channel, run_id):
        return (channel in CHANNELS and not self._any_busy() and self.workflow.current(channel)
                and self.provenance.get(channel, {}).get("run_id") == run_id)

    def _save_chart(self, data_url, heading, turkish, metadata, channel, run_id):
        name = re.sub(r"[^\w.-]+", "_", heading).strip("_") or "chart"
        dialog = QFileDialog(None, "Grafiği kaydet" if turkish else "Save chart")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("PNG (*.png)")
        dialog.setDefaultSuffix("png")
        dialog.selectFile(name + ".png")
        if not dialog.exec():
            return ""
        path = Path(dialog.selectedFiles()[0])
        if not self._chart_current(channel, run_id):
            return "Eski sonuç: yeniden çalıştırın." if turkish else "Stale result: rerun first."
        try:
            write_chart_png(path, data_url, metadata)
        except (ValueError, OSError):
            return "Kaydedilemedi; yeni bir dosya adı seçin." if turkish else "Could not save; choose a new filename."
        return "PNG kaydedildi." if turkish else "PNG saved."

    @Property(str, notify=changed)
    def filename(self):
        return self.name

    @Property('QVariantMap', notify=changed)
    def profile(self):
        return self.data

    @Property(str, notify=changed)
    def status(self):
        return self.message

    @Property(int, notify=changed)
    def progress(self):
        return self.percent

    @Property(bool, notify=changed)
    def busy(self):
        return self.running

    @Slot()
    def choose(self):
        path, _ = QFileDialog.getOpenFileName(None, 'CSV / TSV', '', 'Data (*.csv *.tsv)')
        if path:
            self.load(QUrl.fromLocalFile(path))

    @Slot(QUrl)
    def load(self, url):
        if self.cnn_worker or self.running or self.science_worker or self.prep_worker or self.lab_worker or self.model_worker or self.search_worker or self.training_worker or not url.isLocalFile():
            return
        self.workflow_audit = WorkflowAuditGate(); self._audit_approved_stamp = None
        self.pipeline_registry.invalidate(); self.role_registry.clear(); self.workflow.reset(); self.model_revisions.clear(); self.provenance.clear(); self.workflowChanged.emit()
        self.cnn_result = {}; self.cnn_error = ""; self.cnnChanged.emit()
        self.data = {}
        self.model_result = None
        self.model_summary = {}
        self.model_history = []
        self.model_error = ""
        self.modelChanged.emit()
        self.lab_message = {}
        self.search_report = {}; self.search_error = ""; self.search_progress = {}; self.searchChanged.emit()
        self.validation_plan = None
        self.prep_result = None
        self.prep_error = ""
        self.prepChanged.emit()
        self.science_data = {}
        self.analysis_preview_data = {}
        self._split_attempted = False
        self.science_error = ""
        self.scienceChanged.emit()
        self.explorer = None
        self.name = Path(url.toLocalFile()).name
        self.percent = 0
        self.message = ''
        self.running = True
        self.worker = ProfileThread(url.toLocalFile(), self)
        self.worker.retain_records = True
        self.worker.result.connect(self.result)
        self.worker.failed.connect(self.failure)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.finished)
        self.changed.emit()
        self.worker.start()

    @Slot(object)
    def result(self, data):
        self.explorer = Explorer(data.pop("records"), data["types"])
        self.data = data
        self.changed.emit()

    @Slot(str)
    def failure(self, message):
        self.message = message
        self.changed.emit()

    @Slot(int)
    def update_progress(self, value):
        self.percent = value
        self.changed.emit()

    @Slot()
    def finished(self):
        self.running = False
        self.worker.deleteLater()
        self.worker = None
        self.changed.emit()

    @Slot(str, int, int, bool, int, str, int, int, int, bool, result='QVariantMap')
    def explore(self, query, quality, column, ascending, field, term, page, size, secondary, secondary_ascending):
        if self.explorer is None:
            return {'total': 0, 'rows': []}
        rows = self.explorer.select(query, quality, column, ascending, field, term, secondary, secondary_ascending)
        return {'total': len(rows), 'rows': [list(r) for r in rows[page*size:(page+1)*size]], 'duplicates': [self.explorer.counts[r] > 1 for r in rows[page*size:(page+1)*size]]}

    @Slot(str, int, int, bool, int, str, int, bool)
    def exportCsv(self, query, quality, column, ascending, field, term, secondary, secondary_ascending):
        if self.explorer is None:
            return
        path, _ = QFileDialog.getSaveFileName(None, 'Export CSV', '', 'CSV (*.csv)')
        if not path:
            return
        try:
            # Exclusive creation prevents overwriting the source or any existing file.
            with open(path, 'x', encoding='utf-8-sig', newline='') as stream:
                stream.write(self.explorer.csv_text(self.data['columns'], self.explorer.select(query, quality, column, ascending, field, term, secondary, secondary_ascending)))
        except OSError as exc:
            self.message = str(exc)
            self.changed.emit()

    @Property(bool, notify=prepChanged)
    def prepBusy(self):
        return self.prep_worker is not None or self.lab_worker is not None or self.model_worker is not None or self.cnn_worker is not None or self.search_worker is not None or self.training_worker is not None

    @Property('QVariantMap', notify=prepChanged)
    def prepSummary(self):
        return self.prep_result.manifest if self.prep_result else {}

    @Property(str, notify=prepChanged)
    def prepError(self):
        return self.prep_error

    @Slot(int, int, str, int, int, int, bool, 'QVariantList')
    def runPrep(self, target, group, mode, train, val, seed, dedup, steps):
        self.runPrepC(target,group,mode,train,val,seed,dedup,steps,-1)

    @Slot(int,int,str,int,int,int,bool,'QVariantList',int)
    def runPrepC(self,target,group,mode,train,val,seed,dedup,steps,timestamp):
        self.runPrepSelected(target,group,mode,train,val,seed,dedup,steps,timestamp,[])

    @Slot(int,int,str,int,int,int,bool,'QVariantList',int,'QVariantList')
    def runPrepSelected(self,target,group,mode,train,val,seed,dedup,steps,timestamp,excluded):
        self.runPrepRoles(target,group,mode,train,val,seed,dedup,steps,timestamp,excluded,-1)

    @Slot(int,int,str,int,int,int,bool,'QVariantList',int,'QVariantList',int)
    def runPrepRoles(self,target,group,mode,train,val,seed,dedup,steps,timestamp,excluded,identifier):
        self.runPrepMode(target,group,mode,train,val,seed,dedup,steps,timestamp,excluded,identifier,"expert")

    @Slot(str,'QVariantList',result='QVariantMap')
    def stagePreprocessingAdvice(self, mode, selected):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():
            return {"error":"Current training diagnostics required"}
        try:
            if mode!=self.prep_result.manifest.get("preprocessing_mode",{}).get("mode"):
                raise ValueError("Requested advice mode is not the current fitted mode")
            result=stage_mode_draft(self.prep_result,self.prep_result.manifest["mode_report"],mode,list(selected))
            self._pending_mode_draft=result
            return {"steps":result["steps"],"receipt":result["receipt"]}
        except (ValueError,TypeError,KeyError) as exc:
            return {"error":str(exc)}

    @Slot(int,int,str,int,int,int,bool,'QVariantList',int,'QVariantList',int,str)
    def runPrepMode(self,target,group,mode,train,val,seed,dedup,steps,timestamp,excluded,identifier,workflow_mode):
        if self.explorer is None or self._any_busy():
            return
        try:
            if workflow_mode not in PREPROCESSING_MODES:raise ValueError("Unknown preprocessing workflow mode")
            roles = self.role_registry.require_preprocessing(self.data["sha256"], target, group, timestamp, identifier, excluded, [dict(s) for s in steps], mode)
        except (ValueError, TypeError, KeyError) as exc:
            self.prep_error = str(exc)
            self.prepChanged.emit()
            return
        pending=getattr(self,"_pending_mode_draft",None)
        receipt=None; history=[]
        previous=self.prep_result.manifest.get("preprocessing_mode",{}) if self.prep_result else {}
        previous_config=self.provenance.get("prep",{}).get("configuration",{})
        raw_steps=[dict(s) for s in steps]
        if pending and pending["steps"]==raw_steps and pending["receipt"]["mode"]==workflow_mode and pending["receipt"]["source_sha256"]==self.data["sha256"]:
            receipt=pending["receipt"];history=list(previous.get("decisions",[]))+[receipt]
        elif self.prep_result and previous_config.get("steps")==raw_steps and self.prep_result.manifest["source_sha256"]==self.data["sha256"]:
            history=list(previous.get("decisions",[]));receipt=history[-1] if history else None
        self._pending_mode_draft=None
        self.model_result = None
        self.model_summary = {}
        self.model_error = ""
        self.modelChanged.emit()
        self.pipeline_registry.invalidate()
        self._split_attempted = True
        self.prep_result = None
        self.validation_plan = None
        self.lab_message = {}
        self.prep_error = ""
        args = (self.explorer.records, self.data["columns"], self.data["sha256"], target, group, mode, train, val, seed, dedup, [dict(s) for s in steps],timestamp,list(excluded))
        self.prep_worker = PrepThread(args,self,identifier,workflow_mode,receipt,history)
        try:
            self._workflow_start("prep", dict(target=target,group=group,mode=mode,train=train,validation=val,seed=seed,dedup=dedup,steps=[dict(s) for s in steps],timestamp=timestamp,excluded=list(excluded),identifier=identifier,role_identity=roles.identity,workflow_mode=workflow_mode,mode_decision=receipt,mode_decisions=history))
        except (ValueError, TypeError, KeyError) as exc:
            self.prep_worker.deleteLater(); self.prep_worker=None
            self.prep_failed(str(exc))
            return
        self.workflow.clear("model"); self.workflow.clear("comparison"); self.workflow.clear("validation"); self.workflow.clear("multi"); self.workflowChanged.emit()
        self.prep_worker.ready.connect(self.prep_ready)
        self.prep_worker.failed.connect(self.prep_failed)
        self.prep_worker.finished.connect(self.prep_finished)
        self.prepChanged.emit()
        self.prep_worker.start()

    @Slot(object)
    def prep_ready(self, result):
        result.manifest["role_identity"] = self.provenance["prep"]["configuration"]["role_identity"]
        try:
            self.provenance["prep"] = attach_artifact(self.provenance["prep"], result.manifest, "preprocessing_manifest")
        except (ValueError, TypeError, KeyError) as exc:
            self.prep_failed(str(exc)); return
        self.prep_result = result
        self._workflow_complete("prep")
        self.prepChanged.emit()

    @Slot(str)
    def prep_failed(self, error):
        self._workflow_fail("prep")
        self.prep_error = error
        self.prepChanged.emit()

    @Slot()
    def prep_finished(self):
        if self.workflow.status("prep") == "RUNNING": self._workflow_fail("prep")
        self.prep_worker.deleteLater()
        self.prep_worker = None
        self.prepChanged.emit()

    @Slot(str, int, result='QVariantMap')
    def prepPreview(self, partition, page):
        if self.prep_result is None:
            return {"columns":[],"rows":[],"total":0}
        return prep_preview(self.prep_result, partition, page)

    @Slot(str, int, result='QVariantMap')
    def prepBefore(self, partition, page):
        if self.prep_result is None or self.explorer is None:
            return {"columns":[],"rows":[],"total":0}
        current=prep_preview(self.prep_result,partition,page)
        return {"columns":self.data["columns"],"total":current["total"],
                "rows":[[r[0],*[v[:512] for v in self.explorer.records[r[0]-1]]] for r in current["rows"]]}

    @Slot(int,str,str,int,result="QVariantMap")
    def studioComparison(self,source,output,filter_key,page):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():
            return {"error":"Current fitted pipeline required"}
        try:
            return studio_comparison(self.explorer.records,self.prep_result,source,output,filter_key,page)
        except (ValueError,TypeError,KeyError,ArithmeticError) as exc:return {"error":str(exc)}

    @Slot(int,str,result=str)
    def exportStudioComparison(self,source,output):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():return ""
        path,_=QFileDialog.getSaveFileName(None,"Training pairs / Eğitim çiftleri","XTRUST_TRAINING_PAIRS.csv","CSV (*.csv)")
        if not path:return ""
        try:
            return f"CSV saved / kaydedildi: {studio_export(self.explorer.records,self.prep_result,source,output,path)}"
        except (ValueError,TypeError,KeyError,OSError) as exc:return str(exc)

    @Slot(int,int,str,result="QVariantMap")
    def temporalResamplePreview(self, feature, interval, reducer):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():
            return {"error":"Current chronological pipeline required"}
        try:
            result=temporal_resample_preview(self.explorer.records,self.prep_result,feature,interval,reducer)
            result["rows"]=result["rows"][:50]
            return result
        except (ValueError,TypeError,OverflowError) as exc:
            return {"error":str(exc)}

    @Slot(int,int,result=str)
    def exportTemporalSorted(self,timestamp,group):
        if self.explorer is None or self._any_busy():return ""
        path,_=QFileDialog.getSaveFileName(None,"Chronological CSV / Kronolojik CSV","XTRUST_CHRONOLOGICAL.csv","CSV (*.csv)")
        if not path:return ""
        try:
            count=export_temporal_sorted(self.explorer.records,self.data["columns"],timestamp,group,Path(path))
            return f"CSV saved / kaydedildi: {count}"
        except (OSError,ValueError,TypeError) as exc:return str(exc)

    def _audit_context(self):
        if self.explorer is None or self.prep_result is None or not self.data.get("sha256"):
            raise ValueError("Current fitted dataset required")
        return (self.explorer.records, self.prep_result, self.workflow,
                self.role_registry, self.pipeline_registry, self.protocol_registry, self.data["sha256"])

    def _audit_stamp(self):
        return (self.data.get("sha256"), self.workflow.role_identity,
                self.workflow.protocol_identity, self.workflow.entries["prep"].revision,
                self.workflow.entries["validation"].revision, self.pipeline_registry.revision,
                self.workflow.current("prep"), self.workflow.current("validation"))

    @Property(bool, notify=workflowChanged)
    def workflowAuditApproved(self):
        # Cheap display projection. Every execution re-assesses real evidence.
        return self._audit_approved_stamp is not None and self._audit_approved_stamp == self._audit_stamp()

    @Slot(result="QVariantMap")
    def assessWorkflowAudit(self):
        try:
            if self._any_busy():
                raise ValueError("Wait for active work to finish")
            return self.workflow_audit.assess(*self._audit_context())
        except (ValueError, TypeError, KeyError, ArithmeticError, IndexError, RuntimeError) as exc:
            return {"error": str(exc)}

    @Slot(str, str, result="QVariantMap")
    def approveWorkflowAudit(self, expected_id, reason):
        try:
            if self._any_busy():
                raise ValueError("Wait for active work to finish")
            approval = self.workflow_audit.approve(*self._audit_context(), expected_id=expected_id, reason=reason)
            self._audit_approved_stamp = self._audit_stamp()
            self.workflowChanged.emit()
            return {"status": "APPROVED", "receipt": approval.receipt}
        except (ValueError, TypeError, KeyError, ArithmeticError, IndexError, RuntimeError) as exc:
            return {"status": "BLOCKED", "error": str(exc)}

    def _require_workflow_audit(self):
        try:
            return self.workflow_audit.require(*self._audit_context())
        except (ValueError, TypeError, KeyError, ArithmeticError, IndexError, RuntimeError) as exc:
            if self._audit_approved_stamp is not None:
                self._audit_approved_stamp = None
                self.workflowChanged.emit()
            raise ValueError("Scientific Audit / Bilimsel Denetim: " + str(exc)) from exc

    @Slot(result=str)
    def exportWorkflowAuditApproval(self):
        try:
            if self._any_busy():
                raise ValueError("Wait for active work to finish")
            approval = self._require_workflow_audit()
            path, _ = QFileDialog.getSaveFileName(None, "Scientific audit approval / Bilimsel denetim onayı",
                                                  "XTRUST_AUDIT_APPROVAL.json", "JSON (*.json)")
            if not path:
                return ""
            if self._require_workflow_audit() != approval:
                raise ValueError("Audit changed; refresh")
            assessment = self.workflow_audit.assess(*self._audit_context())
            with Path(path).open("x", encoding="utf-8") as stream:
                json.dump({"assessment": assessment, "approval": approval.receipt}, stream,
                          ensure_ascii=False, indent=2, allow_nan=False)
            return "JSON saved / kaydedildi"
        except (ValueError, TypeError, KeyError, ArithmeticError, OSError, RuntimeError) as exc:
            return str(exc)

    def _scientific_audit(self):
        if self._any_busy() or not self.prep_result or not self.workflow.current("prep"):
            raise ValueError("Current fitted pipeline required")
        roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
        approval = self.pipeline_registry.require(self.prep_result, roles) if self.pipelineStatus == "APPROVED" else None
        protocol = self.protocol_registry.require(roles.dataset_id, roles.identity) if self.workflow.protocol_identity else None
        return audit_receipt(self.prep_result, self.workflow, self.provenance, approval.identity if approval else None, protocol)

    @Slot(result="QVariantMap")
    def scientificAudit(self):
        try:
            return self._scientific_audit()
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            return {"error": str(exc)}

    @Slot(str,result=str)
    def exportScientificAudit(self, expected_sha):
        try:
            receipt = self._scientific_audit()
            if receipt["receipt_sha256"] != expected_sha:
                raise ValueError("Audit changed; refresh before export")
            path, _ = QFileDialog.getSaveFileName(None, "Scientific audit / Bilimsel denetim", "XTRUST_SCIENTIFIC_AUDIT.json", "JSON (*.json)")
            if not path:
                return ""
            current = self._scientific_audit()
            if current["receipt_sha256"] != expected_sha:
                raise ValueError("Audit changed; refresh before export")
            export_receipt(current, path)
            return "JSON saved / kaydedildi"
        except (ValueError, TypeError, KeyError, ArithmeticError, OSError) as exc:
            return str(exc)

    @Slot(bool,result=bool)
    def copyPrepManifest(self, turkish):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():
            return False
        text=json.dumps(self.prep_result.manifest,ensure_ascii=False,indent=2,allow_nan=False)
        QApplication.clipboard().setText(text)
        return QApplication.clipboard().text()==text

    @Slot(bool,result=str)
    def exportPrep(self,turkish):
        if not self.prep_result or not self.workflow.current("prep") or self._any_busy():
            return ""
        dialog=QFileDialog(None,"Bölümleri dışa aktar" if turkish else "Export data partitions")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("ZIP (*.zip)")
        dialog.setDefaultSuffix("zip")
        dialog.selectFile("XTRUST_PREPROCESSED.zip")
        if not dialog.exec():
            return ""
        try:
            export_bundle(self.prep_result,Path(dialog.selectedFiles()[0]))
        except (OSError,ValueError) as exc:
            return ("Dışa aktarım başarısız: " if turkish else "Export failed: ")+str(exc)
        return "ZIP kaydedildi." if turkish else "ZIP saved."

    @Slot(str,bool,result=str)
    def savePrepPlan(self,plan,turkish):
        if not self.explorer or self._any_busy():return ""
        path,_=QFileDialog.getSaveFileName(None,"İşlem taslağını kaydet" if turkish else "Save pipeline draft","XTRUST_PIPELINE.json","JSON (*.json)")
        if not path:return ""
        try:
            save_plan(json.loads(plan),self.data["columns"],Path(path))
            return "Taslak kaydedildi." if turkish else "Draft saved."
        except (OSError,ValueError,TypeError) as exc:
            return str(exc)

    @Slot(bool,result='QVariantMap')
    def loadPrepPlan(self,turkish):
        if not self.explorer or self._any_busy():return {}
        path,_=QFileDialog.getOpenFileName(None,"İşlem taslağını aç" if turkish else "Load pipeline draft","","JSON (*.json)")
        if not path:return {}
        try:return load_plan(self.data["columns"],Path(path))
        except (OSError,ValueError,TypeError) as exc:return {"error":str(exc)}

    @Property('QVariantMap',notify=prepChanged)
    def labSummary(self):
        return self.lab_message

    @Property(bool,notify=workflowChanged)
    def validationReady(self):
        return self.validation_plan is not None and self.workflow.current("validation")

    def _lab_start(self,task,args,configuration=None):
        if self._any_busy():return
        self.lab_message={}
        self.workflow.clear("comparison")
        self.workflow.clear("multi")
        self.lab_channel = {compare:"comparison", run_approved_csv:"multi", plan_validation:"validation"}.get(task)
        self.lab_worker=LabThread(task,args,self)
        if self.lab_channel:
            try:
                self._workflow_start(self.lab_channel, configuration)
            except (ValueError, TypeError, KeyError, RuntimeError) as exc:
                self._workflow_fail(self.lab_channel)
                self.lab_worker.deleteLater(); self.lab_worker=None; self.lab_channel=None
                self.lab_message={"error":str(exc)}
                self.workflowChanged.emit(); self.prepChanged.emit()
                return
        self.workflowChanged.emit()
        self.comparison_progress = {}
        self.comparison_cancel_requested = False
        self.lab_worker.progress.connect(self._comparison_progress)
        self.lab_worker.ready.connect(self._lab_ready)
        self.lab_worker.failed.connect(self._lab_failed)
        self.lab_worker.finished.connect(self._lab_finished)
        self.prepChanged.emit();self.lab_worker.start()

    @Slot(object)
    def _lab_ready(self,result):
        if self.lab_channel == "comparison" and self.comparison_cancel_requested:
            self._lab_failed("Comparison cancelled; no partial ranking published")
            return
        if self.lab_channel and result:
            try:
                self.provenance[self.lab_channel] = attach_artifact(self.provenance[self.lab_channel], result, self.lab_channel+"_report")
                self._candidate_complete(self.lab_channel, result)
            except (ValueError, TypeError, KeyError) as exc:
                self._lab_failed(str(exc)); return
        if self.lab_channel in ("comparison", "multi") and result:
            result = {**result, "provenance": self.provenance[self.lab_channel]}
        if result and result.get("schema")=="xtrust-validation-plan-v1":
            self.validation_plan=result
            self.lab_message={**result,"folds":[{k:v for k,v in f.items() if k not in ("train_ids","validation_ids")} for f in result["folds"]]}
        else:self.lab_message=result or {"kind":"saved"}
        if self.lab_channel:
            if not result and self.lab_channel in CANDIDATE_CHANNELS:
                self._lab_failed("Candidate execution returned no result")
                return
            self._workflow_complete(self.lab_channel)
        self.prepChanged.emit()

    @Slot(str)
    def _lab_failed(self,error):
        if self.lab_channel:
            self._workflow_fail(self.lab_channel, self.lab_channel == "comparison" and self.comparison_cancel_requested)
        self.lab_message={"error":error};self.prepChanged.emit()

    @Slot()
    def _lab_finished(self):
        if self.lab_channel and self.workflow.status(self.lab_channel) == "RUNNING": self._workflow_fail(self.lab_channel, self.lab_channel == "comparison" and self.comparison_cancel_requested)
        self.lab_worker.deleteLater();self.lab_worker=None;self.lab_channel=None;self.prepChanged.emit()

    @Slot(bool)
    def saveFitted(self,turkish):
        if not self.prep_result or self._any_busy() or not self.workflow.current("prep") or not self.prep_result.manifest.get("fitted_exportable"):return
        path,_=QFileDialog.getSaveFileName(None,"Eğitilmiş pipeline" if turkish else "Save fitted pipeline","XTRUST_FITTED.json","JSON (*.json)")
        if path:self._lab_start(save_fitted,(self.prep_result,Path(path)))

    @Slot(bool)
    def applyFitted(self,turkish):
        if not self.explorer or self._any_busy():return
        src,_=QFileDialog.getOpenFileName(None,"Eğitilmiş pipeline aç" if turkish else "Open fitted pipeline","","JSON (*.json)")
        if not src:return
        dst,_=QFileDialog.getSaveFileName(None,"Yeni CSV kaydet" if turkish else "Save transformed CSV","XTRUST_TRANSFORMED.csv","CSV (*.csv)")
        if dst:self._lab_start(transform_to_csv,(src,self.data["columns"],self.explorer.records,dst))

    @Slot(str,int,int,int,int)
    def createValidation(self,mode,k,seed,timestamp,gap):
        if not self.prep_result or self._any_busy() or not self.workflow.current("prep"):return
        self.protocol_registry.revoke()
        self.workflowChanged.emit()
        self.validation_plan=None
        self._lab_start(plan_validation,(self.explorer.records,self.prep_result,mode,k,seed,timestamp,gap),dict(mode=mode,k=k,seed=seed,timestamp=timestamp,gap=gap))

    @Property(str, notify=workflowChanged)
    def pipelineStatus(self):
        if self.prep_result is not None and self.workflow.current("prep"):
            return self.pipeline_registry.status
        return "STALE" if self.pipeline_registry.approved else "NOT_RUN"

    @Slot(result=str)
    def approvePipeline(self):
        if self._any_busy() or self.prep_result is None or not self.workflow.current("prep"):
            return "Current fitted pipeline required"
        try:
            m = self.prep_result.manifest
            roles = self.role_registry.require_model(self.data["sha256"], m, m.get("role_identity"))
            self.pipeline_registry.publish(roles.dataset_id, roles.identity, LockedProtocol.from_prepared(self.prep_result).split_id, m["pipeline_spec"])
            self.pipeline_registry.approve(self.prep_result, roles)
            self.workflowChanged.emit()
            return "Pipeline approved / Pipeline onaylandı"
        except (ValueError, TypeError, KeyError) as exc:
            return str(exc)

    @Property(str, notify=workflowChanged)
    def approvedProtocolId(self):
        return self.workflow.protocol_identity or ""

    @Slot(str, result=str)
    def approveValidation(self, expected_id):
        if self._any_busy() or not self.validationReady or not self.workflow.current("prep"):
            return "Current validation plan required"
        try:
            protocol = LockedProtocol.from_prepared(self.prep_result).with_validation(self.validation_plan)
            if protocol.validation_id != expected_id:
                raise ValueError("Validation plan changed")
            self.protocol_registry.stage(protocol)
            from PySide6.QtCore import QStandardPaths
            archive = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)) / "protocols"
            save_protocol(protocol, archive)
            self.protocol_registry.approve(protocol.validation_id)
            self.workflowChanged.emit()
            return "Protocol locked / Protokol kilitlendi"
        except (ValueError, KeyError, TypeError, OSError) as exc:
            return str(exc)

    @Slot(bool,result=str)
    def exportValidation(self,turkish):
        if not self.validation_plan or self._any_busy() or not self.workflow.current("validation"):return ""
        path,_=QFileDialog.getSaveFileName(None,"Fold planı kaydet" if turkish else "Save fold indices","XTRUST_FOLDS.json","JSON (*.json)")
        if not path:return ""
        try:export_validation(self.validation_plan,path);return "JSON kaydedildi." if turkish else "JSON saved."
        except (OSError,ValueError,TypeError) as exc:return str(exc)

    @Property(bool, notify=modelChanged)
    def modelBusy(self):
        return self.model_worker is not None

    @Property('QVariantMap', notify=modelChanged)
    def modelSummary(self):
        return self.model_summary

    @Property(str, notify=modelChanged)
    def modelError(self):
        return self.model_error

    @Property('QVariantList', notify=modelChanged)
    def modelHistory(self):
        return [{k:r[k] for k in ("id","model","task","mode","target","created_utc","elapsed_ms")} for r in self.model_history]

    def _multi_context(self, features, targets, protected):
        if not self.explorer or self._any_busy():
            raise ValueError("No idle dataset")
        roles = self.role_registry.publish_multi(self.data["sha256"], list(features), list(targets))
        protected = sorted(set(protected) | {roles.columns[i] for i in (roles.identifier, roles.group, roles.timestamp) if i >= 0})
        return roles, protected

    @Slot("QVariantList", "QVariantList", "QVariantList", result="QVariantMap")
    def assessMultiTarget(self, features, targets, protected):
        try:
            roles, protected = self._multi_context(features, targets, protected)
            return assess_holdout(csv_records(self.explorer.records, self.data["columns"], features, targets), features, targets, protected_columns=protected)
        except (ValueError, TypeError, KeyError) as exc:
            return {"error": str(exc)}

    @Slot("QVariantList", "QVariantList", str, str)
    @Slot("QVariantList", "QVariantList", str, str, "QVariantList")
    @Slot("QVariantList", "QVariantList", str, str, "QVariantList", str, str)
    def runMultiTarget(self, features, targets, task, name, protected=(), assessment_id="", reason=""):
        if not self.explorer or self._any_busy():
            return
        try:
            self._require_open_holdout()
            roles, protected = self._multi_context(features, targets, protected)
            if not assessment_id:
                raise ValueError("Explicit multi-target audit approval required")
        except (ValueError, TypeError, KeyError) as exc:
            self.workflow.fail("multi")
            self.lab_message = {"error": str(exc)}
            self.workflowChanged.emit(); self.prepChanged.emit()
            return
        self._lab_start(run_approved_csv, (self.explorer.records, self.data["columns"], list(features), list(targets), task, name, protected, assessment_id, reason), dict(features=list(features),targets=list(targets),task=task,seed=42,model=name,protected=protected,role_identity=roles.identity,assessment_id=assessment_id))

    @Slot(bool, result=str)
    def exportMultiTarget(self, turkish):
        if self._any_busy() or not self.workflow.current("multi") or self.lab_message.get("validation_mode") != "random_holdout_75_25":
            return ""
        path, _ = QFileDialog.getSaveFileName(None, "Raporu kaydet" if turkish else "Save report", "XTRUST_MULTITARGET.json", "JSON (*.json)")
        if not path:
            return ""
        try:
            export_holdout_report(self.lab_message, path)
            return "Rapor kaydedildi" if turkish else "Report saved"
        except (OSError, ValueError, TypeError, KeyError) as exc:
            return str(exc)

    @Slot(bool, str, result=str)
    def exportComparison(self, turkish, fmt):
        if self._any_busy() or not self.workflow.current('comparison') or self.lab_message.get('kind') != 'comparison' or fmt not in ('json', 'csv', 'xlsx'):
            return ''
        path, _ = QFileDialog.getSaveFileName(None, 'Karşılaştırmayı kaydet' if turkish else 'Save comparison', 'XTRUST_COMPARISON.' + fmt, fmt.upper() + ' (*.' + fmt + ')')
        if not path:
            return ''
        try:
            export_comparison(self.lab_message, path)
            return 'Rapor kaydedildi' if turkish else 'Report saved'
        except (OSError, ValueError, TypeError, KeyError) as exc:
            return str(exc)

    @Property('QVariantMap', notify=prepChanged)
    def comparisonProgress(self):
        return getattr(self, 'comparison_progress', {})

    @Property(bool, notify=prepChanged)
    def comparisonBusy(self):
        return self.lab_worker is not None and self.lab_worker.task is compare

    @Slot(int,int,str)
    def _comparison_progress(self, done, total, name):
        self.comparison_progress = dict(done=done,total=total,model=name)
        self.prepChanged.emit()

    @Slot()
    def cancelComparison(self):
        if self.comparisonBusy and self.workflow.status("comparison")=="RUNNING":
            self.comparison_cancel_requested = True
            self.lab_worker.requestInterruption()

    @Slot(str,result="QVariantList")
    def comparisonMetrics(self, task):
        return list(METRICS.get(task, ()))

    @Slot(str,"QVariantList","QVariantList",str,int,int,int)
    def runComparison(self, task, models, metrics, mode, k, seed, gap):
        self._run_comparison(task, models, metrics, mode, k, seed, gap)

    @Slot(str,"QVariantList","QVariantList",str,int,int,int,str,str)
    def runFeatureComparison(self, task, models, metrics, mode, k, seed, gap, draft, snapshot):
        from xtrust.application.feature_training import FeatureApproval
        self._run_comparison(task, models, metrics, mode, k, seed, gap, draft, FeatureApproval(snapshot))

    def _selection_request(self, task, models, metrics, mode, k, seed, gap, comparison,
                           feature_draft=None, feature_approval=None, test_confirmed=False):
        if self.prep_result is None or self.explorer is None or self._any_busy() or not self.workflow.current("prep"):
            raise ValueError("Current fitted dataset and idle workflow required")
        self._require_open_holdout()
        roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
        protocol = self.protocol_registry.require(self.data["sha256"], roles.identity)
        approval = self.pipeline_registry.require(self.prep_result, roles)
        self._require_workflow_audit()
        if mode=="test":
            raise ValueError("Independent test is reserved for the final evaluation gateway.")
        checked = selection_preflight(self.prep_result,protocol,task,models,mode,k,seed,gap,
                     comparison=comparison,metrics=metrics,roles=roles,pipeline_registry=self.pipeline_registry,
                     feature_draft=feature_draft,feature_approval=feature_approval)
        config=dict(task=task,mode=mode,k=k,seed=seed,gap=gap,role_identity=roles.identity,
                    validation_id=protocol.validation_id,split_id=protocol.split_id,pipeline_id=approval.identity,
                    feature_draft=feature_draft,feature_approval_id=None if feature_approval is None else feature_approval.identity)
        if comparison:
            config.update(models=models,metrics=metrics)
        else:
            config.update(model=models[0]["name"],parameters=models[0].get("params",{}),test_confirmed=bool(test_confirmed))
        return roles,protocol,config,checked

    @Property("QVariantMap", notify=workflowChanged)
    def selectionProtocol(self):
        if self.pipelineStatus!="APPROVED" or not self.approvedProtocolId:
            return {}
        try:
            roles=self.role_registry.current
            protocol=self.protocol_registry.require(self.data["sha256"],roles.identity)
            return locked_selection_protocol(protocol)
        except (ValueError,TypeError,KeyError,AttributeError):
            return {}

    @Property("QVariantMap", notify=workflowChanged)
    def stagedSelections(self):
        return self.manual_selection.snapshot(self.workflow)

    @Slot(str,"QVariantList","QVariantList",bool,str,int,int,int,str,str,result="QVariantMap")
    def stageModelSelection(self,task,models,metrics,comparison,mode,k,seed,gap,draft,snapshot):
        """Explicit no-fit manual candidate registration, not an execution slot."""
        from xtrust.application.feature_training import FeatureApproval
        try:
            if mode in ("test","nested"):
                raise ValueError("Only validation candidates can be staged")
            feature_approval=FeatureApproval(snapshot) if snapshot else None
            _,_,config,checked=self._selection_request(task,list(models),list(metrics),mode,k,seed,gap,
                      comparison,draft or None,feature_approval)
            channel="comparison" if comparison else "model"
            run=self.manual_selection.stage(self._make_run(channel,config),checked,self.candidate_registry,self.workflow)
            self.workflowChanged.emit()
            return dict(status="READY",run_id=run["run_id"],candidate_ids=run["candidate_ids"],**checked)
        except (ValueError,TypeError,KeyError,RuntimeError) as exc:
            return dict(status="BLOCKED",error=str(exc))

    def _run_comparison(self, task, models, metrics, mode, k, seed, gap, draft=None, feature_approval=None):
        if not self.explorer or self.prep_result is None or self._any_busy() or not self.workflow.current("prep"):
            return
        try:
            roles,protocol,config,_=self._selection_request(task,list(models),list(metrics),mode,k,seed,gap,True,draft,feature_approval)
        except (ValueError, TypeError, KeyError) as exc:
            self.lab_message={"error":str(exc)};self.prepChanged.emit();return
        self._lab_start(compare,(self.explorer.records,self.prep_result,task,list(models),list(metrics),mode,k,seed,gap,protocol,None if draft is None else (roles,self.pipeline_registry,draft,feature_approval)),config)

    @Property(bool, notify=searchChanged)
    def searchBusy(self):
        return self.search_worker is not None

    @Property("QVariantMap", notify=searchChanged)
    def searchSummary(self):
        return self.search_report

    @Property(str, notify=searchChanged)
    def searchError(self):
        return self.search_error

    @Property("QVariantMap", notify=searchChanged)
    def searchProgress(self):
        return self.search_progress

    @Slot(str,result="QVariantList")
    def searchObjectives(self, task):
        return search_objectives(task)

    @Slot(str,"QVariantList",result=str)
    def searchPreset(self, task, names):
        try:
            return json.dumps(search_preset(task,list(names)),indent=2,ensure_ascii=False)
        except (ValueError,TypeError,KeyError):
            return ""

    @Slot(str,str,str,str,"QVariantList",str,int,int,bool,int)
    def runSearch(self,task,origin,strategy,objective,names,draft,budget,search_seed,prune,patience):
        if self._any_busy() or not self.explorer or not self.prep_result or not self.workflow.current("prep"):
            return
        self.search_error="";self.search_progress={}
        try:
            self._require_open_holdout()
            self._require_workflow_audit()
            if not 0<len(draft)<=50000:raise ValueError("Search draft size exceeded")
            def unique(pairs):
                value={}
                for key,item in pairs:
                    if key in value:raise ValueError("Duplicate JSON key")
                    value[key]=item
                return value
            spaces=json.loads(draft,object_pairs_hook=unique)
            if not isinstance(spaces,dict) or len(names)!=len(set(names)) or set(spaces)!=set(names):
                raise ValueError("Search draft must match the chosen models")
            roles=self.role_registry.require_model(self.data["sha256"],self.prep_result.manifest,self.prep_result.manifest.get("role_identity"))
            protocol=self.protocol_registry.require(self.data["sha256"],roles.identity)
            config=prepare_search(self.prep_result,roles,self.pipeline_registry,protocol,task,origin,strategy,
                                  objective,spaces,budget,search_seed,prune,patience)
            self.search_worker=LabThread(run_search,(self.explorer.records,self.prep_result,roles,self.pipeline_registry,protocol,config),self)
            self._workflow_start("search",config)
        except (ValueError,TypeError,KeyError,RuntimeError,ArithmeticError) as exc:
            self.search_error=str(exc);self.searchChanged.emit()
            if self.search_worker is not None:
                self.search_worker.deleteLater();self.search_worker=None
            return
        self.search_report={};self.search_cancel_requested=False
        self.search_worker.progress.connect(self._search_progress)
        self.search_worker.ready.connect(self._search_ready)
        self.search_worker.failed.connect(self._search_failed)
        self.search_worker.finished.connect(self._search_finished)
        self.searchChanged.emit();self.prepChanged.emit();self.search_worker.start()

    @Slot(int,int,str)
    def _search_progress(self, done,total,model):
        self.search_progress=dict(done=done,total=total,model=model);self.searchChanged.emit()

    @Slot()
    def cancelSearch(self):
        if self.search_worker and self.workflow.status("search")=="RUNNING":
            self.search_cancel_requested=True;self.search_worker.requestInterruption()

    @Slot(object)
    def _search_ready(self,report):
        if self.search_cancel_requested:
            self._search_failed("Search cancelled; no partial ranking published");return
        try:
            receipt=attach_artifact(self.provenance["search"],report,"search_report")
            receipt["candidate_ids"]=self.candidate_registry.record_search(receipt,report,self.workflow)
            self.provenance["search"]=receipt
            self.search_report={**report,"provenance":receipt}
            if report["status"]=="NO_VALID_TRIAL":
                self.search_error="All trials failed or were pruned; no valid ranking"
                self._workflow_fail("search")
            else:self._workflow_complete("search")
        except (ValueError,TypeError,KeyError,RuntimeError) as exc:
            self._search_failed(str(exc));return
        self.searchChanged.emit()

    @Slot(str)
    def _search_failed(self,error):
        self.search_report={};self.search_error=error
        self._workflow_fail("search",self.search_cancel_requested);self.searchChanged.emit()

    @Slot()
    def _search_finished(self):
        if self.workflow.status("search")=="RUNNING":self._search_failed("Search terminated without a report")
        self.search_worker.deleteLater();self.search_worker=None
        self.searchChanged.emit();self.prepChanged.emit()

    def _training_context(self):
        self._require_open_holdout()
        self._require_workflow_audit()
        roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
        protocol = self.protocol_registry.require(self.data["sha256"], roles.identity)
        return self.prep_result, roles, self.pipeline_registry, protocol

    @Property(bool, notify=trainingChanged)
    def trainingBusy(self):
        return self.training_worker is not None

    @Property("QVariantMap", notify=trainingChanged)
    def trainingEvent(self):
        return self.training_event

    @Property("QVariantList", notify=trainingChanged)
    def trainingHistory(self):
        return self.training_history

    @Property("QVariantMap", notify=trainingChanged)
    def trainingCurves(self):
        return self.training_curves

    @Property(str, notify=trainingChanged)
    def trainingError(self):
        return self.training_error

    @Slot(bool)
    def trainManualReady(self, comparison):
        if self._any_busy() or not self.workflow.current("prep"):
            return
        channel = "comparison" if comparison else "model"
        self.training_receipt = None
        self.training_event = {}
        self.training_history = []
        self.training_curves = {}
        self.training_error = ""
        self.training_ticket = None
        self.training_channel = channel
        try:
            context = self._training_context()
            run = self.manual_selection.peek(channel, self.workflow)
            args = (*context, self.candidate_registry, self.workflow, run)
            handoff = prepare_manual_handoff(*args)
            self.training_ticket = begin_manual_handoff(*args, handoff)
            self.training_worker = LabThread(run_approved_queue, (self.workflow_audit, self._audit_context(), self._require_workflow_audit().receipt, handoff["queue"]), self)
            self.training_worker.lifecycle.connect(self._training_event)
            self.training_worker.ready.connect(self._training_ready)
            self.training_worker.failed.connect(self._training_failed)
            self.training_worker.finished.connect(self._training_finished)
            self.training_worker.start()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self._training_failed(str(exc))
        self.trainingChanged.emit(); self.prepChanged.emit(); self.workflowChanged.emit()

    @Slot()
    def trainSearchWinner(self):
        if self._any_busy() or not self.workflow.current("search") or not self.workflow.current("prep"):
            return
        self.training_ticket = None
        self.training_channel = "search"
        self.training_receipt = None
        self.training_event = {}
        self.training_history = []
        self.training_curves = {}
        self.training_error = ""
        try:
            context = self._training_context()
            report = {k:v for k,v in self.search_report.items() if k != "provenance"}
            receipt = self.provenance["search"]
            args = (*context, self.candidate_registry, self.workflow, receipt, report)
            handoff = prepare_search_handoff(*args)
            self.training_worker = LabThread(run_approved_search, (self.workflow_audit, self._audit_context(), self._require_workflow_audit().receipt, self.candidate_registry, receipt, report, handoff), self)
            self.training_worker.lifecycle.connect(self._training_event)
            self.training_worker.ready.connect(self._training_ready)
            self.training_worker.failed.connect(self._training_failed)
            self.training_worker.finished.connect(self._training_finished)
            self.training_worker.start()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.training_error = str(exc)
        self.trainingChanged.emit(); self.prepChanged.emit()

    @Slot(object)
    def _training_event(self, event):
        self.training_event = event
        self.training_history = [*self.training_history, {k: event[k] for k in ("elapsed_seconds", "cpu_percent", "rss_bytes", "completed_folds") if k in event}][-512:]
        if "fold" in event:
            self.training_curves = {"candidate": event.get("candidate"), "fold": event["fold"], **event.get("curves", {})}
        self.trainingChanged.emit()

    @Slot(object)
    def _training_ready(self, result):
        try:
            if self.training_worker.isInterruptionRequested() or not self.workflow.current("prep") or (self.training_ticket is None and not self.workflow.current("search")):
                raise ValueError("Training cancelled or stale")
            receipt = make_receipt(result, *self._training_context())
            from xtrust.application.provenance_chain import require_training_approval
            require_training_approval(receipt, self._require_workflow_audit().receipt)
            if self.training_ticket is not None:
                completed = finish_manual_handoff(self.candidate_registry, self.workflow, self.training_ticket, result)
                self.provenance[self.training_channel] = completed["receipt"]
                self.training_ticket = None
                self.workflowChanged.emit()
            self.training_receipt = receipt
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self._training_failed(str(exc))
        self.trainingChanged.emit()

    @Slot(str)
    def _training_failed(self, error):
        if self.training_ticket is not None:
            fail_manual_handoff(self.candidate_registry, self.workflow, self.training_ticket, bool(self.training_worker and self.training_worker.isInterruptionRequested()))
            self.training_ticket = None
            self.workflowChanged.emit()
        self.training_receipt = None
        self.training_error = error
        self.trainingChanged.emit()

    @Slot()
    def _training_finished(self):
        self.training_worker.deleteLater(); self.training_worker = None
        self.trainingChanged.emit(); self.prepChanged.emit()

    @Slot()
    def cancelTraining(self):
        if self.training_worker:
            self.training_worker.requestInterruption()

    @Property("QVariantList", notify=trainingChanged)
    def finalCandidates(self):
        if not self.training_receipt or not self.workflow.current(self.training_channel) or not self.workflow.current("prep"):
            return []
        return [r["name"] for r in self.training_receipt["payload"]["result"]["configuration"]["requests"]]

    def _require_open_holdout(self):
        from xtrust.application.independent_test import require_open_holdout
        try:
            require_open_holdout(self._holdout_ledger(), self.data.get("sha256"))
        except OSError as exc:
            raise ValueError("Holdout ledger unavailable") from exc

    def _holdout_ledger(self):
        location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
        if not location:
            raise ValueError("Persistent local data directory unavailable")
        return Path(location) / "XTrust" / "independent-test-v1"

    @Slot(result=str)
    def independentTestStatus(self):
        from xtrust.application.independent_test import holdout_status
        try:
            return holdout_status(self._holdout_ledger(), self.data.get("sha256"))
        except (ValueError, OSError):
            return "UNAVAILABLE"

    @Property(str, notify=trainingChanged)
    def independentTestReport(self):
        return json.dumps(self.independent_result, ensure_ascii=False, indent=2) if self.independent_result else ""

    @Slot(int, bool, bool)
    def evaluateFinalCandidate(self, index, confirmed, consent):
        from xtrust.application.independent_test import evaluate_once
        if self._any_busy() or not confirmed or not 0 <= index < len(self.finalCandidates):
            return
        try:
            context = self._training_context()
            ledger = self._holdout_ledger()
            if self.independentTestStatus() != "AVAILABLE":
                raise ValueError("Independent test unavailable or already reserved")
            audit_context = self._audit_context()
            approval = self._require_workflow_audit()
            def require_audit():
                if self.workflow_audit.require(*audit_context) != approval:
                    raise ValueError("Scientific approval changed")
                return approval.receipt
            task = partial(evaluate_once, self.explorer.records, *context, self.training_receipt, index,
                           ledger=ledger, require_audit=require_audit, confirmed=True, allow_training_data=consent)
            self.independent_result = {}
            self.training_error = ""
            self.training_worker = LabThread(task, (), self)
            self.training_worker.ready.connect(self._independent_test_ready)
            self.training_worker.failed.connect(self._final_bundle_failed)
            self.training_worker.finished.connect(self._training_finished)
            self.training_worker.start()
            self.trainingChanged.emit(); self.prepChanged.emit()
        except (ValueError, TypeError, KeyError, RuntimeError, OSError) as exc:
            self._final_bundle_failed(str(exc))

    @Slot(object)
    def _independent_test_ready(self, result):
        self.independent_result = result
        self.trainingChanged.emit()

    @Slot(int, bool, bool)
    def saveFinalBundle(self, index, consent, turkish):
        from xtrust.application.final_model import fit_final, bind_replay, export_bundle
        if self._any_busy() or not 0 <= index < len(self.finalCandidates):
            return
        try:
            context = self._training_context()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self._final_bundle_failed(str(exc))
            return
        path, _ = QFileDialog.getSaveFileName(None, "Model paketi" if turkish else "Model bundle", "XTRUST_MODEL.json", "JSON (*.json)")
        if not path:
            return
        try:
            context = self._training_context()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self._final_bundle_failed(str(exc))
            return
        def task():
            from xtrust.application.provenance_chain import require_training_approval
            require_training_approval(self.training_receipt, self._require_workflow_audit().receipt)
            artifact = fit_final(self.explorer.records, *context, self.training_receipt, index, allow_training_data=consent)
            bundle = bind_replay(artifact, *context[:3])
            export_bundle(path, bundle, allow_sensitive=consent)
            return path
        self.training_error = ""
        self.training_worker = LabThread(task, (), self)
        self.training_worker.ready.connect(self._final_bundle_ready)
        self.training_worker.failed.connect(self._final_bundle_failed)
        self.training_worker.finished.connect(self._training_finished)
        self.training_worker.start()
        self.trainingChanged.emit(); self.prepChanged.emit()

    @Slot(bool)
    def predictModelCsv(self, turkish):
        from xtrust.application.prediction_studio import predict_csv
        if self._any_busy():
            return
        model, _ = QFileDialog.getOpenFileName(None, "Model paketi" if turkish else "Model bundle", "", "JSON (*.json)")
        if not model:
            return
        source, _ = QFileDialog.getOpenFileName(None, "Girdi verisi" if turkish else "Input data", "", "CSV (*.csv)")
        if not source:
            return
        output, _ = QFileDialog.getSaveFileName(None, "Tahminler" if turkish else "Predictions", "XTRUST_PREDICTIONS.csv", "CSV (*.csv)")
        if not output:
            return
        self.training_error = ""
        self.training_worker = LabThread(predict_csv, (model, source, output), self)
        self.training_worker.ready.connect(self._prediction_csv_ready)
        self.training_worker.failed.connect(self._final_bundle_failed)
        self.training_worker.finished.connect(self._training_finished)
        self.training_worker.start()
        self.trainingChanged.emit(); self.prepChanged.emit()

    @Slot(object)
    def _prediction_csv_ready(self, count):
        self.training_error = f"Predictions saved / Tahminler kaydedildi: {count}"
        self.trainingChanged.emit()

    @Slot(object)
    def _final_bundle_ready(self, path):
        self.training_error = "Model bundle saved / Model paketi kaydedildi: " + path
        self.trainingChanged.emit()

    @Slot(str)
    def _final_bundle_failed(self, error):
        self.training_error = error
        self.trainingChanged.emit()

    @Slot(bool, result=str)
    def exportTrainingReport(self, turkish):
        if self._any_busy() or not self.training_receipt or not self.workflow.current(self.training_channel) or not self.workflow.current("prep"):
            return "No current training receipt" if not turkish else "Güncel eğitim kaydı yok"
        path, _ = QFileDialog.getSaveFileName(None, "Eğitim raporu" if turkish else "Training report", "XTRUST_TRAINING.json", "JSON (*.json)")
        if not path: return ""
        try:
            export_training_report(path, self.training_receipt, *self._training_context())
        except (ValueError, TypeError, KeyError, RuntimeError, OSError) as exc:
            return str(exc)
        return "Eğitim raporu kaydedildi" if turkish else "Training report saved"

    @Slot(bool,result=str)
    def exportSearch(self,turkish):
        if self._any_busy() or not self.workflow.current("search") or not self.search_report:return ""
        path,_=QFileDialog.getSaveFileName(None,"Arama raporunu kaydet" if turkish else "Save search report","XTRUST_SEARCH.json","JSON (*.json)")
        if not path:return ""
        try:export_search(self.search_report,path)
        except (ValueError,TypeError,OSError) as exc:return str(exc)
        return "Arama raporu kaydedildi" if turkish else "Search report saved"

    @Slot(str,result="QVariantList")
    def unifiedSpecs(self, task):
        return unified_specs(task)

    @Slot(str,result="QVariantList")
    def modelSpecs(self,task):
        return [dict(m, **catalog_metadata(m["key"],task)) for m in model_specs(task)]

    @Slot(str,str,str,int,int,int,"QVariantMap",bool)
    def runModelConfigured(self,task,name,mode,k,seed,gap,params,test_confirmed):
        self.runModel(task,name,mode,k,seed,gap,dict(params),test_confirmed)

    @Slot(str,str,str,int,int,int,"QVariantMap",bool,str,str)
    def runFeatureModelConfigured(self,task,name,mode,k,seed,gap,params,test_confirmed,draft,approval_snapshot):
        from xtrust.application.feature_training import FeatureApproval
        self.runModel(task,name,mode,k,seed,gap,dict(params),test_confirmed,draft,FeatureApproval(approval_snapshot))

    @Slot(str,result=str)
    def approveFeatureDraft(self,draft):
        try:
            from xtrust.application.feature_training import approve_feature_steps
            roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
            protocol = self.protocol_registry.require(self.data["sha256"], roles.identity)
            steps = json.loads(draft)
            if not isinstance(steps,list) or not steps: raise ValueError("Nonempty feature draft required")
            return approve_feature_steps(self.prep_result,roles,self.pipeline_registry,protocol,steps).snapshot
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            self.model_error=str(exc); self.modelChanged.emit(); return ""

    @Slot(str,str,str,int,int,int,float,bool)
    def runModel(self,task,name,mode,k,seed,gap,param,test_confirmed,feature_draft=None,feature_approval=None):
        if self.prep_result is None or self.explorer is None or self._any_busy() or not self.workflow.current("prep"):return
        try:
            roles,protocol,config,_=self._selection_request(task,[dict(name=name,params=param)],[],mode,k,seed,gap,False,feature_draft,feature_approval,test_confirmed)
        except (ValueError,TypeError,KeyError) as exc:
            self.model_error=str(exc);self.modelChanged.emit();return
        self.model_result=None;self.model_summary={};self.model_error=""
        self.model_worker=LabThread(run_selected_experiment,(self.explorer.records,self.prep_result,roles,self.pipeline_registry,protocol,task,name,mode,k,seed,gap,param,feature_draft,feature_approval),self)
        try:
            self._workflow_start("model",config)
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.model_worker.deleteLater(); self.model_worker=None
            self._model_failed(str(exc))
            return
        self.model_worker.ready.connect(self._model_ready)
        self.model_worker.failed.connect(self._model_failed)
        self.model_worker.finished.connect(self._model_finished)
        self.modelChanged.emit();self.prepChanged.emit();self.model_worker.start()

    @Slot(object)
    def _model_ready(self,result):
        try:
            self.provenance["model"] = attach_artifact(self.provenance["model"], result, "model_report")
            self._candidate_complete("model", result)
        except (ValueError, TypeError, KeyError) as exc:
            self._model_failed(str(exc)); return
        result={**result,"provenance":self.provenance["model"]}
        self.model_result=result;self.model_summary=overview(result)
        revision = self._workflow_complete("model")
        self.model_revisions[result["id"]] = revision
        self.model_history=([result]+self.model_history)[:10]
        self.model_revisions = {r["id"]: self.model_revisions[r["id"]] for r in self.model_history}
        self.modelChanged.emit()

    @Slot(str)
    def _model_failed(self,error):
        self._workflow_fail("model")
        self.model_error=error;self.modelChanged.emit()

    @Slot()
    def _model_finished(self):
        if self.workflow.status("model") == "RUNNING": self._workflow_fail("model")
        self.model_worker.deleteLater();self.model_worker=None
        self.modelChanged.emit();self.prepChanged.emit()

    @Slot(int)
    def selectExperiment(self,index):
        if self._any_busy() or not 0<=index<len(self.model_history):return
        self.model_result=self.model_history[index];self.model_summary=overview(self.model_result);self.model_error=""
        self.provenance["model"]=self.model_result["provenance"]
        self.workflow.select("model", self.model_revisions[self.model_result["id"]]); self.workflowChanged.emit()
        self.modelChanged.emit()

    @Slot(result=str)
    def modelReport(self):
        return model_report(self.model_result) if self.workflow.current("model") and not self._any_busy() else ""

    @Slot(bool,result=str)
    def exportModel(self,turkish):
        if self._any_busy() or not self.model_result or not self.workflow.current("model"):return ""
        path,_=QFileDialog.getSaveFileName(None,"Deneyi kaydet" if turkish else "Save experiment","experiment.zip","ZIP (*.zip)")
        if not path:return ""
        try:export_experiment(self.model_result,Path(path))
        except (ValueError,OSError) as exc:return str(exc)
        return "Deney ZIP kaydedildi." if turkish else "Experiment ZIP saved."

    @Property('QVariantMap', notify=workflowChanged)
    def analysisPreview(self):
        return self.analysis_preview_data if self.workflow.current("analysis_preview") else {}

    @Property(bool, notify=workflowChanged)
    def analysisPreviewEnabled(self):
        roles = self.role_registry.current
        if self.explorer is None or roles is None or roles.dataset_id != self.data.get("sha256") or roles.identity != self.workflow.role_identity:
            return False
        if self._split_attempted:
            return self.prep_result is not None and self.workflow.current("prep")
        return True

    @Slot(int, int)
    def analyzePreview(self, a, b):
        """Separate exploratory or split-training dashboard; never a CV approval."""
        if self._any_busy() or not self.analysisPreviewEnabled:
            return
        self.analysis_preview_data = {}
        self.science_error = ""
        try:
            if self._split_attempted:
                roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
                explorer, profile = split_training_snapshot(self.explorer.records, self.prep_result)
                upstream = self.provenance["prep"]["run_id"]
            else:
                roles = self.role_registry.current
                explorer, profile = exploratory_snapshot(self.explorer.records, self.data["columns"], self.data["sha256"])
                upstream = None
            config = dict(variable_a=a, variable_b=b, role_identity=roles.identity, scope=profile["scope"],
                          split_id=profile["split_id"], validation_id=None)
            run = {**make_provenance("analysis_preview", self.data["sha256"],config,upstream), "runtime":runtime_identity()}
            self.workflow.start("analysis_preview")
            self.provenance["analysis_preview"] = run
            self.science_worker = ScienceThread(explorer, profile, a, b, self)
            self.science_worker.ready.connect(self.previewAnalysisReady)
            self.science_worker.failed.connect(self.previewAnalysisFailed)
            self.science_worker.finished.connect(self.previewAnalysisFinished)
            self.workflowChanged.emit(); self.scienceChanged.emit()
            self.science_worker.start()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.previewAnalysisFailed(str(exc))

    @Slot(object)
    def previewAnalysisReady(self, data):
        try:
            run = self.provenance["analysis_preview"]
            cfg = run["configuration"]
            if any(data.get(key) != cfg[key] for key in ("scope","split_id","validation_id")):
                raise ValueError("Preview analysis scope mismatch")
            self.provenance["analysis_preview"] = attach_artifact(run,data,"analysis_preview_dashboard")
            self.analysis_preview_data = {**data,"provenance":self.provenance["analysis_preview"]}
            self._workflow_complete("analysis_preview")
            self.scienceChanged.emit()
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            self.previewAnalysisFailed(str(exc))

    @Slot(str)
    def previewAnalysisFailed(self, error):
        self._workflow_fail("analysis_preview")
        self.science_error = error
        self.scienceChanged.emit()

    @Slot()
    def previewAnalysisFinished(self):
        if self.workflow.status("analysis_preview") == "RUNNING":
            self._workflow_fail("analysis_preview")
        self.science_worker.deleteLater()
        self.science_worker = None
        self.scienceChanged.emit()

    @Slot(bool, result=str)
    def previewAnalysisReport(self, turkish):
        return report_text(self.analysis_preview_data,turkish) if self.workflow.current("analysis_preview") and self.analysis_preview_data else ""

    @Slot(bool, result=bool)
    def copyPreviewAnalysisReport(self, turkish):
        if self._any_busy():
            return False
        text = self.previewAnalysisReport(turkish)
        if not text:
            return False
        QApplication.clipboard().setText(text)
        return QApplication.clipboard().text() == text

    @Property('QVariantMap', notify=workflowChanged)
    def science(self):
        return self.science_data if self.workflow.current("science") else {}

    @Property(bool, notify=scienceChanged)
    def scienceBusy(self):
        return self.science_worker is not None

    @Property(str, notify=scienceChanged)
    def scienceError(self):
        return self.science_error

    def _science_snapshot(self):
        if not self.explorer or not self.prep_result or not self.workflow.current("prep"):
            raise ValueError("Current prepared dataset required")
        roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
        protocol = self.protocol_registry.require(self.data["sha256"], roles.identity)
        return training_snapshot(self.explorer.records, self.prep_result, protocol)

    @Slot(int, int)
    def analyze(self, a, b):
        if self.explorer is None or self._any_busy():
            return
        self.science_data = {}
        self.science_error = ""
        try:
            explorer, profile = self._science_snapshot()
        except (ValueError, TypeError, KeyError) as exc:
            self.science_failure(str(exc)); return
        self.science_worker = ScienceThread(explorer, profile, a, b, self)
        try:
            self._workflow_start("science",dict(variable_a=a,variable_b=b,validation_id=profile["validation_id"],split_id=profile["split_id"],role_identity=self.workflow.role_identity,scope="train_only"))
        except (ValueError, TypeError, KeyError) as exc:
            self.science_worker.deleteLater(); self.science_worker=None
            self.science_failure(str(exc))
            return
        self.science_worker.ready.connect(self.science_result)
        self.science_worker.failed.connect(self.science_failure)
        self.science_worker.finished.connect(self.science_finished)
        self.scienceChanged.emit()
        self.science_worker.start()

    @Slot(object)
    def science_result(self, data):
        try:
            self.provenance["science"] = attach_artifact(self.provenance["science"], data, "science_dashboard")
        except (ValueError, TypeError, KeyError) as exc:
            self.science_failure(str(exc)); return
        self.science_data = {**data,"provenance":self.provenance["science"]}
        self._workflow_complete("science")
        self.scienceChanged.emit()

    @Slot(str)
    def science_failure(self, error):
        self._workflow_fail("science")
        self.science_error = error
        self.scienceChanged.emit()

    @Slot()
    def science_finished(self):
        if self.workflow.status("science") == "RUNNING": self._workflow_fail("science")
        self.science_worker.deleteLater()
        self.science_worker = None
        self.scienceChanged.emit()

    @Slot(str, int, int)
    def analyzeAdvanced(self, method, a, b):
        if self._any_busy() or not self.explorer or not self.prep_result or not self.workflow.current("prep"):
            return
        try:
            roles = self.role_registry.require_model(self.data["sha256"], self.prep_result.manifest, self.prep_result.manifest.get("role_identity"))
            protocol = self.protocol_registry.require(self.data["sha256"], roles.identity)
        except (ValueError, TypeError, KeyError) as exc:
            self.science_error = str(exc); self.scienceChanged.emit(); return
        self.science_error = ""
        self._advanced_run = {**make_provenance("advanced_science", self.data["sha256"],
            dict(method=method, variable_a=a, variable_b=b, role_identity=roles.identity,
                 split_id=protocol.split_id, validation_id=protocol.validation_id, scope="train_only"),
            self.provenance["prep"]["run_id"]), "runtime": runtime_identity()}
        self.science_worker = LabThread(advanced_json, (self.explorer.records, self.prep_result, protocol, method, a, b), self)
        self.science_worker.ready.connect(self.advancedReady)
        self.science_worker.failed.connect(self.advancedFailed)
        self.science_worker.finished.connect(self.advancedFinished)
        self.scienceChanged.emit(); self.science_worker.start()

    advancedResult = Signal(str)

    @Slot(object)
    def advancedReady(self, result):
        try:
            run = self._advanced_run
            config = run["configuration"]
            if (not self.workflow.current("prep") or self.provenance["prep"]["run_id"] != run["upstream_run_id"]
                    or self.workflow.role_identity != config["role_identity"]
                    or self.workflow.protocol_identity != config["validation_id"]):
                raise ValueError("Advanced analysis became stale; rerun")
            report = json.loads(result)
            if report["split_id"] != config["split_id"] or report["validation_id"] != config["validation_id"] or report["scope"] != "train_only":
                raise ValueError("Advanced analysis provenance mismatch")
            report["provenance"] = attach_artifact(run, report, "advanced_scientific_report")
            self.advancedResult.emit(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            self.advancedFailed(str(exc))

    @Slot(str)
    def advancedFailed(self, error):
        self.advancedResult.emit("Analysis unavailable: " + error)

    @Slot()
    def advancedFinished(self):
        self.science_worker.deleteLater(); self.science_worker = None; self.scienceChanged.emit()

    @Slot(bool, result=str)
    def reportText(self, turkish):
        return report_text(self.science_data, turkish) if self.workflow.current("science") and self.science_data else ""

    @Slot(bool, result=bool)
    def copyScientificReport(self, turkish):
        if self._any_busy() or not self.workflow.current("science"):return False
        text = self.reportText(turkish)
        if not text:
            return False
        QApplication.clipboard().setText(text)
        return QApplication.clipboard().text() == text

    @Slot(int, int, result=str)
    def scientificReport(self, a, b):
        if self.explorer is None:
            return "No dataset"
        try:
            explorer, profile = self._science_snapshot()
            return report(explorer, profile["columns"], a, b, scope="train_only")
        except (ValueError, ArithmeticError, TypeError, KeyError) as exc:
            return "Analysis unavailable: " + str(exc)

    @Slot()
    def copyFingerprint(self):
        QApplication.clipboard().setText(self.data.get("sha256", ""))

    @Slot()
    def cancel(self):
        if self.worker:
            self.worker.requestInterruption()


def main():
    app = QApplication(sys.argv)
    bridge = Bridge()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty('backend', bridge)
    engine.load(str(Path(__file__).with_name('Studio.qml')))
    if not engine.rootObjects():
        return 1
    if "--startup-smoke" in sys.argv or "--startup-smoke-report" in sys.argv:
        root = engine.rootObjects()[0]
        def check_startup():
            required = ("preprocessingPane", "modelPane", "cnnTrainingPane", "scientificAuditPanel")
            report = dict(release=RELEASE_CANDIDATE, visible=bool(root.property("visible")),
                          workflow_ready=bool(root.property("workflowReady")), title=root.property("title"),
                          required_objects={name:root.findChild(QObject,name) is not None for name in required},
                          workflow_status=bridge.workflowStatus, width=root.width(), height=root.height(),
                          minimum_width=root.minimumWidth(), minimum_height=root.minimumHeight(),
                          device_pixel_ratio=root.devicePixelRatio())
            ok = (report["visible"] and report["workflow_ready"] and RELEASE_CANDIDATE in report["title"]
                  and all(report["required_objects"].values()) and set(report["workflow_status"].values()) == {"NOT_RUN"}
                  and report["width"] >= report["minimum_width"] and report["height"] >= report["minimum_height"])
            if "--startup-smoke-report" in sys.argv:
                try:
                    path = Path(sys.argv[sys.argv.index("--startup-smoke-report")+1])
                    with path.open("x", encoding="utf-8") as f:
                        json.dump(report, f, indent=2, allow_nan=False)
                except (OSError, IndexError, ValueError):
                    app.exit(4);return
            app.exit(0 if ok else 2)
        QTimer.singleShot(1000, check_startup)
        QTimer.singleShot(15000, lambda: app.exit(3))
        code = app.exec()
        del root
        del engine
        return code
    result = app.exec()
    if bridge.worker:
        bridge.worker.requestInterruption()
        bridge.worker.wait()
    if bridge.science_worker:
        bridge.science_worker.wait()
    if bridge.prep_worker:
        bridge.prep_worker.wait()
    if bridge.lab_worker:
        bridge.lab_worker.wait()
    if bridge.model_worker:
        bridge.model_worker.wait()
    if bridge.training_worker:
        bridge.training_worker.requestInterruption()
        bridge.training_worker.wait()
    if bridge.search_worker:
        bridge.search_worker.requestInterruption()
        bridge.search_worker.wait()
    if bridge.cnn_worker:
        bridge.cnn_worker.wait()
    del engine
    return result


if __name__ == '__main__':
    sys.exit(main())
