"""Real QML navigation/configuration, asynchronous training, charts and export."""
import sys,tempfile,json
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv);bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1];engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():sys.exit(1)
root=engine.rootObjects()[0];root.setProperty("width",1440);root.setProperty("height",900)
td=tempfile.TemporaryDirectory();out=Path(td.name)/"experiment.zip";state={"phase":0}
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
def model(classification=False):
    root.setProperty("prepPage",False);root.setProperty("modelPage",True)
    obj("modelPane").setProperty("tab",0)
    obj("modelTask").setProperty("currentIndex",1 if classification else 0)
    obj("modelAlgorithm").setProperty("currentIndex",3 if classification else 5)
    assert obj("param_C" if classification else "param_n_estimators") is not None
    field=obj("param_C" if classification else "param_n_estimators")
    field.setProperty("text","2" if classification else "12")
    assert QMetaObject.invokeMethod(field,"textEdited")
    assert not obj("modelValidation").property("visible")
    assert not obj("runModel").property("visible")
    click("continueTraining")
    assert obj("modelValidation").property("visible")
    assert obj("runModel").property("visible")
    obj("modelValidation").setProperty("currentIndex",2 if classification else 1)
    obj("modelFolds").setProperty("currentIndex",2)
    click("runModel")
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        n=state["phase"]
        if n==0:
            assert bridge.profile["rows"]==160;prep();state["phase"]=1
        elif n==1:
            assert bridge.prepSummary,bridge.prepError
            if not ensure_protocol():return
            model();state["phase"]=2
        elif n==2:
            assert bridge.modelSummary,bridge.modelError
            assert bridge.modelSummary["model"]=="rf"
            assert bridge.modelSummary["configured_parameters"]["n_estimators"]==12
            assert bridge.modelSummary["metrics"]["R²"]>.65
            assert bridge.modelSummary["charts"]["importance"]
            assert bridge.modelSummary["fit_ms"]>=0
            assert len(bridge.modelSummary["folds"])==4
            assert len(bridge.modelHistory)==1
            obj("modelPane").setProperty("tab",3)
            state["phase"]=3
        elif n==3:
            if "--capture" in sys.argv:root.grabWindow().save("/tmp/xtrust_advanced_regression.png")
            obj("modelPane").setProperty("tab",7)
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(out),"ZIP")):click("exportExperiment")
            assert out.exists()
            assert bridge.modelReport()
            bridge.load(QUrl.fromLocalFile(str(base/"MODEL_CLASSIFICATION_DEMO.csv")));state["phase"]=4
        elif n==4:
            assert not bridge.modelSummary and not bridge.modelHistory
            prep(True);state["phase"]=5
        elif n==5:
            assert bridge.prepSummary,bridge.prepError
            if not ensure_protocol(True):return
            model(True);state["phase"]=6
        elif n==6:
            assert bridge.modelSummary,bridge.modelError
            assert bridge.modelSummary["model"]=="svm"
            assert bridge.modelSummary["configured_parameters"]["C"]==2
            assert bridge.modelSummary["metrics"]["Accuracy"]>.7
            assert bridge.modelSummary["metrics"]["Log Loss"] is None
            assert bridge.modelSummary["prediction_preview"][0]["decision_score"] is not None
            obj("modelPane").setProperty("tab",3)
            root.setProperty("dark",False);click("toggleStudioLanguage")
            state["phase"]=7
        else:
            if "--capture" in sys.argv:root.grabWindow().save("/tmp/xtrust_advanced_classification.png")
            assert root.setProperty("effects",False)
            assert not obj("modelAuroraWave").property("visible")
            assert root.setProperty("effects",True)
            assert obj("modelAuroraWave").property("visible")
            print("ADVANCED MODEL QML SMOKE PASS");app.exit(0)
    except Exception as exc:
        import traceback;traceback.print_exc();print("ADVANCED MODEL QML SMOKE FAIL:",repr(exc));app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(60000,lambda:app.exit(2))
code=app.exec()
for w in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker,bridge.model_worker):
    if w:w.wait()
td.cleanup();del root;del engine;sys.exit(code)
