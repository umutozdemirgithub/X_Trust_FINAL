"""Native QML scientific dashboard gate with the required approved training protocol."""
import sys
from pathlib import Path
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge
from xtrust.application.scientific_audit import sha

app=QApplication(sys.argv);bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"));assert engine.rootObjects()
root=engine.rootObjects()[0];phase=0;tab=0
def obj(name):
    o=root.findChild(QObject,name)
    if o:return o
    def search(item):
        if item.objectName()==name:return item
        for child in item.childItems():
            found=search(child)
            if found:return found
    return search(root.contentItem())
def setp(name,k,v):assert obj(name).setProperty(k,v)
def click(name):
    o=obj(name);assert o and o.property("enabled"),name
    assert QMetaObject.invokeMethod(o,"clicked")
def check():
    global phase,tab
    if bridge.busy or bridge.prepBusy or bridge.scienceBusy:return
    try:
        if phase==0:
            root.setProperty("rolesPage",True);setp("prepTarget","currentIndex",5)
            click("continueDataAnalysis")
            phase=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing");click("runPreprocessing")
            phase=0
        elif phase==1:
            assert bridge.prepSummary,bridge.prepError
            click("approvePipeline")
            setp("cvMode","currentIndex",0);setp("cvK","currentIndex",1);click("createValidation")
        elif phase==2:
            assert bridge.validationReady,bridge.labSummary
            click("approveValidation");assert bridge.approvedProtocolId
            root.setProperty("prepPage",False);root.setProperty("sciencePage",True)
            setp("scienceVariableA","currentIndex",0);setp("scienceVariableB","currentIndex",2)
            click("runScience")
        elif phase==3:
            result=bridge.science
            assert result.get("scope")=="train_only",bridge.scienceError
            assert result["rows"]==bridge.prepSummary["counts"]["train"]
            assert result["statistics"]["missing"]>0
            assert result["advice"][0][0]=="Missing cells"
            assert result["provenance"]["artifact_sha256"]==sha({k:v for k,v in result.items() if k!="provenance"})
            for k in ("hist","kde","ecdf","qq"):assert k in result["charts"]
            root.setProperty("scienceTab",tab)
            if tab<8:
                if tab==7:
                    assert "Scientific report" in obj("scienceReportText").property("text")
                    click("copyScienceReport")
                    assert QApplication.clipboard().text()==bridge.reportText(False)
                tab+=1;return
            root.setProperty("scienceTab",7)
            root.setProperty("dark",False);click("toggleStudioLanguage")
        elif phase==4:
            assert bridge.workflowStatus["science"]=="CURRENT"
            click("copyScienceReport")
            assert "Bilimsel rapor" in QApplication.clipboard().text()
            assert bridge.scientificAudit().get("receipt_sha256")
            print("SCIENTIFIC DASHBOARD APPROVED TRAINING + QML REPORT/TR/EN PASS");app.exit(0)
        phase+=1
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"PREPROCESSING_MODES_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(250)
QTimer.singleShot(40000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker,bridge.lab_worker,bridge.science_worker):
    if worker:worker.wait()
del root;del engine
sys.exit(code)
