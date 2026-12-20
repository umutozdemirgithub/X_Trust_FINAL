"""Real QML boosting model configuration, asynchronous training, loss chart, and export."""
import sys,tempfile,json
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv);bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1];engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():sys.exit(1)
assert QQuickStyle.name()=="Basic"
root=engine.rootObjects()[0];root.setProperty("width",1440);root.setProperty("height",900)
td=tempfile.TemporaryDirectory();out=Path(td.name)/"comparison.json";state={"phase":0}
def obj(n):
    direct=root.findChild(QObject,n)
    if direct:return direct
    def find(item):
        if item.objectName()==n:return item
        for child in item.childItems():
            result=find(child)
            if result:return result
    return find(root.contentItem())
def click(n):assert obj(n).property("enabled"),n;assert QMetaObject.invokeMethod(obj(n),"clicked")
def ensure_protocol(classification=False, folds_index=2):
    if bridge.pipelineStatus!="APPROVED":
        click("approvePipeline")
        assert bridge.pipelineStatus=="APPROVED",bridge.prepError
        obj("cvMode").setProperty("currentIndex",1 if classification else 0)
        obj("cvK").setProperty("currentIndex",folds_index)
        click("createValidation")
        return False
    if not bridge.approvedProtocolId:
        assert bridge.validationReady,bridge.labSummary
        click("approveValidation")
        assert bridge.approvedProtocolId
        assessment=bridge.assessWorkflowAudit()
        assert not assessment.get("error") and assessment["blockers"]==0,assessment
        decision=bridge.approveWorkflowAudit(assessment["assessment_id"],"Synthetic demo fixture: reviewed warnings for smoke test")
        assert decision["status"]=="APPROVED" and bridge.workflowAuditApproved,decision
    return True
def prep(classification=False):
    root.setProperty("modelPage",False);root.setProperty("prepPage",True);obj("prepTarget").setProperty("currentIndex",4)
    if classification:obj("prepMode").setProperty("currentIndex",2)
    else:
        obj("prepFeature").setProperty("currentIndex",0);obj("prepMethod").setProperty("currentIndex",1);click("prepAdd")
    for i in range(3):
        obj("prepFeature").setProperty("currentIndex",i);obj("prepMethod").setProperty("currentIndex",3);click("prepAdd")
    click("runPreprocessing")
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        n=state["phase"]
        if n==0:
            assert bridge.profile["rows"]==160;prep();state["phase"]=1
        elif n==1:
            assert bridge.prepSummary,bridge.prepError
            if not ensure_protocol(folds_index=1):return
            root.setProperty("prepPage",False);root.setProperty("modelPage",True)
            obj("modelPane").setProperty("tab",0)
            obj("modelTask").setProperty("currentIndex",0)
            obj("compareMode").setProperty("checked",True)
            obj("modelValidation").setProperty("currentIndex",1)
            obj("modelFolds").setProperty("currentIndex",1)
            state["phase"]=2
        elif n==2:
            assert not obj("modelAlgorithm").property("visible")
            assert not obj("runModel").property("visible")
            assert not obj("runComparison").property("visible")
            for name in ("compare_model_linear","compare_model_ridge","compare_metric_MAE","compare_metric_RMSE","compare_metric_R²"):
                item=obj(name);assert item,name
                # Button.click toggles the real checkable control.
                assert QMetaObject.invokeMethod(item,"click"),name
                assert item.property("checked"),name
            state["phase"]=3
        elif n==3:
            obj("modelSearchField").setProperty("text","ridge")
            selected=obj("modelPane").property("comparisonModels")
            if hasattr(selected,"toVariant"):selected=selected.toVariant()
            assert set(selected)=={"linear","ridge"}
            obj("modelSearchField").setProperty("text","")
            field=obj("compare_param_ridge_alpha");assert field
            field.setProperty("text","2.5");assert QMetaObject.invokeMethod(field,"textEdited")
            click("stageModelCandidates")
            pending=bridge.stagedSelections.get("comparison",{})
            assert pending.get("status")=="READY",pending
            assert len(pending["candidate_ids"])==2 and not bridge.comparisonBusy
            assert all(a["status"]=="READY" and not a["validation_evidence_current"] for a in bridge.modelCandidates)
            state["staged_run_id"]=pending["run_id"]
            click("stageModelCandidates")
            assert len(bridge.modelCandidates)==2
            click("continueTraining")
            assert obj("runComparison").property("visible")
            click("runComparison");state["phase"]=4
        elif n==4:
            r=bridge.labSummary;assert r.get("kind")=="comparison",r.get("error")
            assert r["metrics"]==["MAE","RMSE","R²"]
            assert len(r["rows"])==2
            registered=bridge.modelCandidates
            assert {a["run_id"] for a in registered}=={state["staged_run_id"]}
            assert len(registered)==2 and all(a["status"]=="CURRENT" and a["validation_evidence_current"] for a in registered)
            assert {a["candidate_id"] for a in registered}==set(r["provenance"]["candidate_ids"])
            assert {a["experiment_id"] for a in registered}=={e["id"] for e in r["experiments"]}
            assert r["experiments"][1]["configured_parameters"]["alpha"]==2.5
            assert all(not e["outer_test_used"] for e in r["experiments"])
            click("openComparison");state["phase"]=5
        elif n==5:
            assert obj("comparisonResults").property("visible")
            ranked=obj("comparisonResults").property("sortedRows")
            if hasattr(ranked,"toVariant"): ranked=ranked.toVariant()
            assert len(ranked)==2, ranked
            assert ranked[0]["values"]["MAE"] <= ranked[1]["values"]["MAE"], ranked
            for fmt in ("json","csv","xlsx"):
                path=Path(td.name)/("comparison."+fmt)
                with patch.object(QFileDialog,"getSaveFileName",return_value=(str(path),fmt)):click("comparisonExport_"+fmt)
                assert path.is_file() and path.stat().st_size>0
            assert bridge.workflowStatus["comparison"] == "CURRENT"
            obj("modelSeed").setProperty("text","43")
            assert bridge.workflowStatus["comparison"] == "STALE"
            assert not obj("comparisonExport_json").property("enabled")
            with patch.object(QFileDialog,"getSaveFileName",side_effect=AssertionError("stale comparison opened dialog")):
                assert not bridge.exportComparison(False,"json")
            obj("modelPane").setProperty("tab",1)
            obj("modelSeed").setProperty("text","42")
            assert bridge.workflowStatus["comparison"]=="STALE"
            click("runComparison");bridge.cancelComparison();state["phase"]=6
        else:
            assert bridge.labSummary.get("kind")!="comparison", "Cancelled result published"
            assert "cancelled" in bridge.labSummary.get("error", "").lower(),bridge.labSummary
            assert len(bridge.modelCandidates)==4
            assert [a["status"] for a in bridge.modelCandidates].count("CANCELLED")==2
            assert [a["status"] for a in bridge.modelCandidates].count("STALE")==2
            assert len({a["candidate_id"] for a in bridge.modelCandidates})==2
            print("HF01 COMPARISON QML SMOKE PASS");app.exit(0)
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(120000,lambda:app.exit(2))
code=app.exec()
for w in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker,bridge.model_worker):
    if w:w.requestInterruption();w.wait()
td.cleanup();del root;del engine;sys.exit(code)
