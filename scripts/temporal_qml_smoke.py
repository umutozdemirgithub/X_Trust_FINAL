"""Offscreen QML + approved Pipeline/Protocol + single and Arena G09 smoke."""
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
            setp("prepTarget","currentIndex",3)
            setp("prepTimestamp","currentIndex",1)
            click("continueDataAnalysis")
            phase=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing")
            phase=0
            setp("prepMode","currentIndex",3)
            setp("prepFeature","currentIndex",1)
            setp("prepMethod","currentIndex",36)
            click("prepAdd")
            setp("prepFeature","currentIndex",0)
            setp("prepMethod","currentIndex",41)
            click("prepAdd")
            click("runPreprocessing")
        elif phase==1:
            assert bridge.prepSummary.get("temporal_audit"),bridge.prepError
            assert "x__lag_3_available" in bridge.prepSummary["output_columns"]
            assert bridge.temporalResamplePreview(1,5,"mean")["total"]>0
            click("approvePipeline")
            assert bridge.pipelineStatus=="APPROVED",bridge.pipelineStatus
            setp("cvMode","currentIndex",3)
            setp("cvTime","currentIndex",1)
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
            setp("modelTask","currentIndex",0)
            setp("modelAlgorithm","currentIndex",0)
            click("continueTraining")
            setp("modelValidation","currentIndex",4)
            setp("modelFolds","currentIndex",1)
            click("runModel")
        elif phase==3:
            r=bridge.modelSummary
            assert r.get("folds"),bridge.modelError
            assert all(f.get("temporal_steps") for f in r["folds"])
            root.setProperty("dark",False);root.setProperty("turkish",True)
            print("G09 QML TEMPORAL + WALK PASS");app.exit(0)
        phase+=1
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"TIME_SERIES_PREPROCESSING_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(350)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker,bridge.lab_worker,bridge.model_worker):
    if worker:worker.wait()
del root;del engine
sys.exit(code)
