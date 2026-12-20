"""Actual HPO/AutoML QML navigation, locked CV, export, freshness and cancellation."""
import sys,tempfile,json
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject,QPoint,Qt
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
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
def navigate(name):
    item=obj(name);assert item and item.property("visible"),name
    p=item.mapToScene(QPoint(int(item.width()/2),int(item.height()/2)))
    QTest.mouseClick(root,Qt.LeftButton,Qt.NoModifier,QPoint(int(p.x()),int(p.y())))

def check():
    try:
        if bridge.busy or bridge.prepBusy or bridge.trainingBusy:return
        n=state["phase"]
        if n==0:
            assert bridge.profile["rows"]==160;prep();state["phase"]=1
        elif n==1:
            if not ensure_protocol(folds_index=1):return
            navigate("nav_hpo");state["phase"]=2
        elif n==2:
            assert obj("modelPane").property("tab")==9
            assert obj("searchConfigPanel").property("visible")
            obj("searchModel").setProperty("currentIndex",1)
            obj("searchStrategy").setProperty("currentIndex",2)
            click("searchResetPreset")
            assert "ridge" in obj("searchSpace").property("text")
            click("runSearch");state["phase"]=3
        elif n==3:
            assert bridge.workflowStatus["search"]=="CURRENT",bridge.searchError
            r=bridge.searchSummary
            assert r["configuration"]["strategy"]=="bayesian" and r["counts"]=={"COMPLETE":4},r
            assert all(not r[k] for k in ("outer_test_used","outer_validation_used"))
            assert r["trials"][-1]["proposal"]=="bayesian_expected_improvement"
            assert len(bridge.modelCandidates)==4 and all(t["origin"]=="HPO" and t["validation_evidence_current"] for t in bridge.modelCandidates)
            assert set(r["provenance"]["candidate_ids"])=={t["candidate_id"] for t in bridge.modelCandidates}
            assert obj("searchResultsPanel").property("visible")
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(out),"JSON")):click("exportSearch")
            assert json.loads(out.read_text(encoding="utf-8"))["kind"]=="search"
            click("trainSearchWinner");state["phase"]=4
        elif n==4:
            if bridge.trainingBusy:return
            assert not bridge.trainingError,bridge.trainingError
            assert bridge.trainingEvent["state"]=="COMPLETE",bridge.trainingEvent
            assert bridge.trainingEvent["completed_folds"]==bridge.trainingEvent["total_work"]
            assert bridge.finalCandidates,bridge.trainingError
            assert bridge.training_receipt["payload"]["scope"]=="validation_only"
            report=Path(td.name)/"training.json"
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(report),"JSON")):
                bridge.exportTrainingReport(False)
            assert report.is_file()
            obj("searchSeed").setProperty("text","43")
            assert not bridge.finalCandidates
            print("HF06-K13 TRAINING STUDIO QML SMOKE PASS");app.exit(0)
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(180000,lambda:app.exit(2))
code=app.exec()
for w in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker,bridge.model_worker,bridge.search_worker,bridge.training_worker):
    if w:w.requestInterruption();w.wait()
td.cleanup();del root;del engine;sys.exit(code)
