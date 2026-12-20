"""G12 real QML advisor, approval, run linkage, stale gate and export."""
import os
import json
import tempfile
from unittest.mock import patch
from xtrust.application.scientific_audit import verify_receipt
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
advanced=[]
bridge.advancedResult.connect(advanced.append)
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
    if bridge.busy or bridge.prepBusy or bridge.modelBusy or bridge.comparisonBusy or bridge.scienceBusy:return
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
            setp("preprocessingPane","tab",3)
            click("refreshScientificAudit")
            receipt=obj("preprocessingPane").property("scientificReceipt").toVariant()
            assert verify_receipt(receipt) and receipt["pipeline_approval_id"] is None
            assert obj("exportScientificAudit").property("enabled")
            with tempfile.TemporaryDirectory() as temp:
                output=Path(temp)/"audit.json"
                with patch("xtrust.ui.quick.QFileDialog.getSaveFileName",return_value=(str(output),"")):
                    click("exportScientificAudit")
                assert verify_receipt(json.loads(output.read_text(encoding="utf-8")))
            setp("preprocessingPane","tab",2)
            click("approvePipeline")
            assert bridge.pipelineStatus=="APPROVED",bridge.pipelineStatus
            setp("cvMode","currentIndex",1)
            setp("cvK","currentIndex",1)
            click("createValidation")
        elif phase==2:
            assert bridge.validationReady,bridge.labSummary
            click("approveValidation")
            assert bridge.approvedProtocolId
            assert not bridge.workflowAuditApproved
            assert not obj("runModel").property("enabled")
            click("prepTab4")
            click("assessWorkflowAudit")
            assessment=bridge.assessWorkflowAudit()
            assert not assessment.get("error") and assessment["blockers"]==0,assessment
            if assessment["warnings"]:
                assert not obj("approveWorkflowAudit").property("enabled")
                setp("workflowAuditReason","text","Synthetic demo: reviewed assessment warnings")
            click("approveWorkflowAudit")
            assert bridge.workflowAuditApproved
            receipt=bridge.scientificAudit()
            assert receipt.get("validation_approval_id")==bridge.approvedProtocolId,receipt
            assert receipt["pipeline_approval_id"]
            assert next(x for x in receipt["ledger"] if x["channel"]=="validation")["status"]=="CURRENT"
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
            receipt=bridge.scientificAudit();assert not receipt.get("error"),receipt
            runs={v["channel"]:v for v in receipt["ledger"]}
            assert runs["model"]["upstream_run_id"]==runs["prep"]["run_id"]
            assert runs["model"]["artifact_sha256"]
            old=receipt["receipt_sha256"]
            setp("imbalanceMethod","currentIndex",6)
            assert bridge.workflowStatus["model"]=="STALE"
            assert bridge.exportScientificAudit(old)=="Audit changed; refresh before export"
            receipt=bridge.scientificAudit();assert not receipt.get("error"),receipt
            assert next(x for x in receipt["ledger"] if x["channel"]=="model")=={"channel":"model","status":"STALE"}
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
            receipt=bridge.scientificAudit();assert not receipt.get("error"),receipt
            assert next(x for x in receipt["ledger"] if x["channel"]=="comparison")["status"]=="CURRENT"
            bridge.analyze(0,1)
        elif phase==6:
            assert bridge.science.get("provenance"),bridge.scienceError
            receipt=bridge.scientificAudit();assert not receipt.get("error"),receipt
            assert next(x for x in receipt["ledger"] if x["channel"]=="science")["status"]=="CURRENT"
            bridge.analyzeAdvanced("quality",0,1)
        elif phase==7:
            assert advanced, "No advanced result"
            report=json.loads(advanced[-1])
            assert report["provenance"]["artifact_kind"]=="advanced_scientific_report"
            assert report["provenance"]["upstream_run_id"]==bridge.workflowRunIds["prep"]
            root.setProperty("modelPage",False);root.setProperty("prepPage",True)
            setp("preprocessingPane","tab",3);click("refreshScientificAudit")
            if os.getenv("G12_SCREENSHOT"):
                panel=obj("scientificAuditPanel");content=obj("preprocessingPane").property("contentItem")
                content.setProperty("contentY",max(0,panel.mapToItem(content,0,0).y()))
                app.processEvents();root.grabWindow().save(os.getenv("G12_SCREENSHOT"))
            root.setProperty("dark",False);click("toggleStudioLanguage")
        elif phase==8:
            assert bridge.workflowStatus["prep"]=="CURRENT"
            click("refreshScientificAudit")
            assert obj("exportScientificAudit").property("enabled")
            if os.getenv("G12_LIGHT_SCREENSHOT"):
                panel=obj("scientificAuditPanel");content=obj("preprocessingPane").property("contentItem")
                content.setProperty("contentY",max(0,panel.mapToItem(content,0,0).y()))
                app.processEvents();root.grabWindow().save(os.getenv("G12_LIGHT_SCREENSHOT"))
            setp("preprocessingPane","tab",1);click("prepStepRemove1")
            assert bridge.scientificAudit().get("error")
            assert not obj("exportScientificAudit").property("enabled")
            print("G12 SCIENTIFIC AUDIT + APPROVAL + MODEL/ARENA/SCIENCE LINEAGE + STALE EXPORT QML PASS");app.exit(0)
        phase+=1
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_CLASSIFICATION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(350)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker,bridge.lab_worker,bridge.model_worker,bridge.science_worker):
    if worker:worker.wait()
del root;del engine
sys.exit(code)
