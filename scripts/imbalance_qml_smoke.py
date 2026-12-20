"""Offscreen QML + approved Pipeline/Protocol + single and Arena G08 smoke."""
import os
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, QTimer, QMetaObject
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv); bridge=Bridge(); engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
assert engine.rootObjects()
root=engine.rootObjects()[0]
phase=0
def obj(name):
    o=root.findChild(QObject,name)
    if o:return o
    def search(item):
        if item.objectName()==name:return item
        for child in item.childItems():
            found=search(child)
            if found:return found
    return search(root.contentItem())
def click(name):
    o=obj(name);assert o and o.property("enabled"),name
    assert QMetaObject.invokeMethod(o,"clicked"),name
def setp(name,key,value):
    assert obj(name).setProperty(key,value)
def check():
    global phase
    if bridge.busy or bridge.prepBusy or bridge.modelBusy or bridge.comparisonBusy:return
    try:
        if phase==0:
            root.setProperty("rolesPage",True)
            setp("prepTarget","currentIndex",4)
            click("continueDataAnalysis")
            phase=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing")
            phase=0
            setp("prepMode","currentIndex",2)
            for i in range(3):
                setp("prepFeature","currentIndex",i);setp("prepMethod","currentIndex",3);click("prepAdd")
            click("runPreprocessing")
        elif phase==1:
            assert bridge.prepSummary,bridge.prepError
            click("approvePipeline")
            assert bridge.pipelineStatus=="APPROVED",bridge.pipelineStatus
            setp("cvMode","currentIndex",1)
            setp("cvK","currentIndex",1)
            click("createValidation")
        elif phase==2:
            assert bridge.validationReady,bridge.labSummary
            click("approveValidation")
            assert bridge.approvedProtocolId
            assessment=bridge.assessWorkflowAudit()
            assert not assessment.get("error") and assessment["blockers"]==0,assessment
            decision=bridge.approveWorkflowAudit(assessment["assessment_id"],"Synthetic demo fixture: reviewed warnings for smoke test")
            assert decision["status"]=="APPROVED" and bridge.workflowAuditApproved,decision
            root.setProperty("prepPage",False);root.setProperty("modelPage",True)
            setp("modelTask","currentIndex",1)
            setp("modelAlgorithm","currentIndex",0)
            click("continueTraining")
            setp("modelValidation","currentIndex",2);setp("modelFolds","currentIndex",1)
            setp("imbalanceMethod","currentIndex",1)
            click("runModel")
        elif phase==3:
            r=bridge.modelSummary
            assert r.get("imbalance_configuration",{}).get("method")=="random_over",bridge.modelError
            assert r["charts"]["imbalance_after"] and r["charts"]["class_recall"]
            assert bridge.workflowStatus["model"]=="CURRENT"
            setp("imbalanceMethod","currentIndex",6)
            assert bridge.workflowStatus["model"]=="STALE"
            setp("modelPane","tab",0);setp("compareMode","checked",True)
        elif phase==4:
            for name in ("compare_model_logistic","compare_model_tree","compare_metric_G-Mean","compare_metric_MCC"):
                o=obj(name);assert o,name;assert QMetaObject.invokeMethod(o,"click"),name
            click("continueTraining");click("runComparison")
        elif phase==5:
            result=bridge.labSummary
            assert result.get("kind")=="comparison",result.get("error")
            assert len(result["rows"])==2
            assert all(r["imbalance_configuration"]["method"]=="class_weight" for r in result["experiments"])
            root.setProperty("dark",False);root.setProperty("turkish",True)
            print("G08 QML SINGLE + ARENA PASS");app.exit(0)
        phase+=1
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_CLASSIFICATION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(350)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker,bridge.lab_worker,bridge.model_worker):
    if worker:worker.wait()
del root;del engine
sys.exit(code)
