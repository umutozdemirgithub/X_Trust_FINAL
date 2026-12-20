"""Real Qt application test for mode semantics, staging, approval and staleness."""
import sys
from pathlib import Path
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv); bridge=Bridge(); engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"));assert engine.rootObjects()
root=engine.rootObjects()[0];phase=0
def obj(name):
    o=root.findChild(QObject,name)
    if o:return o
    def search(item):
        if item.objectName()==name:return item
        for child in item.childItems():
            found=search(child)
            if found:return found
    return search(root.contentItem())
def setp(name,key,val):assert obj(name).setProperty(key,val)
def click(name):
    o=obj(name);assert o and o.property("enabled"),name
    assert QMetaObject.invokeMethod(o,"clicked")
def check():
    global phase
    if bridge.busy or bridge.prepBusy:return
    try:
        if phase==0:
            root.setProperty("rolesPage",True)
            setp("prepTarget","currentIndex",5)
            # Keep a numeric auxiliary and a mixed feature for review.
            click("continueDataAnalysis")
            phase=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing")
            phase=0
            setp("preprocessingWorkflowMode","currentIndex",0)
            click("runPreprocessing")
        elif phase==1:
            m=bridge.prepSummary;assert m.get("mode_report"),bridge.prepError
            assert m["preprocessing_mode"]["mode"]=="automatic"
            assert not m["pipeline_spec"]
            assert "0:median" in m["mode_report"]["automatic_ids"]
            click("stageAutomaticDraft")
            assert bridge.workflowStatus["prep"]=="STALE"
            assert bridge.pipelineStatus!="APPROVED"
            click("runPreprocessing")
        elif phase==2:
            m=bridge.prepSummary;assert m.get("preprocessing_mode",{}).get("decision"),bridge.prepError
            assert m["preprocessing_mode"]["decision"]["mode"]=="automatic"
            assert any(s["method"]=="median" for s in m["pipeline_spec"])
            click("approvePipeline");assert bridge.pipelineStatus=="APPROVED"
            setp("preprocessingWorkflowMode","currentIndex",2)
            assert bridge.workflowStatus["prep"]=="STALE" and bridge.pipelineStatus=="STALE"
            click("runPreprocessing")
        elif phase==3:
            m=bridge.prepSummary;assert m["preprocessing_mode"]["mode"]=="expert"
            assert m["preprocessing_mode"]["decisions"][0]["mode"]=="automatic"
            assert bridge.stagePreprocessingAdvice("expert",[])["error"]
            setp("preprocessingWorkflowMode","currentIndex",1)
            click("runPreprocessing")
        elif phase==4:
            m=bridge.prepSummary;assert m["preprocessing_mode"]["mode"]=="smart_guided"
            # Smart guided suggests scaling for untreated numeric auxiliary.
            choices=[p for p in m["mode_report"]["suggestions"] if p["step"]["method"]=="standard"]
            assert choices, m["mode_report"]
            click("modeAdvice_"+choices[0]["id"])
            click("runPreprocessing")
        elif phase==5:
            m=bridge.prepSummary;assert m["preprocessing_mode"]["decision"]["mode"]=="smart_guided",bridge.prepError
            assert m["preprocessing_mode"]["decision"]["selected"][0]["step"]["method"]=="standard"
            assert [d["mode"] for d in m["preprocessing_mode"]["decisions"]]==["automatic","smart_guided"]
            root.setProperty("dark",False);root.setProperty("turkish",True)
            print("G10 AUTOMATIC + SMART GUIDED + EXPERT QML PASS");app.exit(0)
        phase+=1
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"PREPROCESSING_MODES_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(350)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker):
    if worker:worker.wait()
del root;del engine
sys.exit(code)
