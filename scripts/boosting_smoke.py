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
def model(classification=False, family="xgb"):
    root.setProperty("prepPage",False);root.setProperty("modelPage",True)
    obj("modelPane").setProperty("tab",0)
    obj("modelTask").setProperty("currentIndex",1 if classification else 0)
    index={"xgb":13,"lgbm":14,"cat":15}[family] if not classification else {"xgb":10,"lgbm":11,"cat":12}[family]
    obj("modelAlgorithm").setProperty("currentIndex",index)
    field=obj("param_n_estimators");assert field
    field.setProperty("text","12");assert QMetaObject.invokeMethod(field,"textEdited")
    assert not obj("modelValidation").property("visible")
    assert not obj("runModel").property("visible")
    click("continueTraining")
    assert obj("modelValidation").property("visible")
    assert obj("runModel").property("visible")
    obj("modelValidation").setProperty("currentIndex",2 if classification else 1)
    obj("modelFolds").setProperty("currentIndex",2)
    click("runModel")

def result(family):
    d=bridge.modelSummary
    assert d,bridge.modelError
    assert d["model"]==family
    assert d["configured_parameters"]["n_estimators"]==12
    assert d["charts"]["importance"] and len(d["charts"]["training_loss"])==12
    assert "boosting_version" in d["environment"]
    assert len(d["folds"])==4
    obj("modelPane").setProperty("tab",3)
    assert obj("boostingLossPlot").property("visible")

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
            result("xgb")
            state["phase"]=3
        elif n==3:
            if "--capture" in sys.argv:root.grabWindow().save("/tmp/xtrust_boost_regression.png")
            model(family="lgbm");state["phase"]=4
        elif n==4:
            result("lgbm")
            state["phase"]=5
        elif n==5:
            obj("modelPane").setProperty("tab",7)
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(out),"ZIP")):click("exportExperiment")
            assert out.exists() and bridge.modelReport()
            bridge.load(QUrl.fromLocalFile(str(base/"MODEL_CLASSIFICATION_DEMO.csv")));state["phase"]=6
        elif n==6:
            assert not bridge.modelSummary and not bridge.modelHistory
            prep(True);state["phase"]=7
        elif n==7:
            assert bridge.prepSummary,bridge.prepError
            if not ensure_protocol(True):return
            model(True,"cat");state["phase"]=8
        elif n==8:
            result("cat")
            assert bridge.modelSummary["metrics"]["Accuracy"]>.7
            assert bridge.modelSummary["metrics"]["Log Loss"] is not None
            root.setProperty("dark",False);click("toggleStudioLanguage")
            state["phase"]=9
        else:
            if "--capture" in sys.argv:root.grabWindow().save("/tmp/xtrust_boost_classification.png")
            assert root.setProperty("effects",False)
            assert not obj("modelAuroraWave").property("visible")
            assert root.setProperty("effects",True)
            assert obj("modelAuroraWave").property("visible")
            print("BOOSTING QML SMOKE PASS");app.exit(0)
    except Exception as exc:
        import traceback;traceback.print_exc();print("BOOSTING QML SMOKE FAIL:",repr(exc));app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(60000,lambda:app.exit(2))
code=app.exec()
for w in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker,bridge.model_worker):
    if w:w.wait()
td.cleanup();del root;del engine;sys.exit(code)
