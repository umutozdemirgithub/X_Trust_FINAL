"""Real Qt studio method search, paired inspection, export, and staleness test."""
import sys
import os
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
            root.setProperty("width",1440);root.setProperty("height",900)
            root.setProperty("rolesPage",True)
            setp("prepTarget","currentIndex",5)
            click("continueDataAnalysis")
            phase=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing")
            phase=0
            setp("preprocessingWorkflowMode","currentIndex",2)
            setp("preprocessingPane","tab",1)
            setp("prepMethodFamily","currentIndex",1)
            setp("prepMethodSearch","text","median")
            assert obj("prepMethod").property("count")==1
            setp("prepFeature","currentIndex",0)
            setp("prepMethod","currentIndex",0)
            click("prepAdd")
            setp("prepMethodFamily","currentIndex",4)
            setp("prepMethodSearch","text","onehot")
            assert obj("prepMethod").property("count")==1
            setp("prepFeature","currentIndex",1)
            setp("prepMethod","currentIndex",0)
            click("prepAdd")
            assert not obj("prepAdd").property("enabled"),"Terminal onehot step should prevent repeat"
            click("runPreprocessing")
        elif phase==1:
            m=bridge.prepSummary
            assert m.get("source_output_lineage"),bridge.prepError
            assert [s["method"] for s in m["pipeline_spec"]]==["median","onehot"]
            setp("preprocessingPane","tab",2)
            setp("studioSource","currentIndex",0)
            setp("studioOutput","currentIndex",0)
            setp("studioFilter","currentIndex",0)
        elif phase==2:
            pane=obj("preprocessingPane");r=pane.property("studioResult").toVariant()
            assert r["scope"]=="outer_train_only" and r["before_missing"]>0 and r["after_missing"]==0
            assert r["histogram"]["paired"]==r["numeric_pairs"]
            assert obj("studioNext").property("enabled")
            click("studioNext")
            assert pane.property("studioPage")==1
            setp("studioFilter","currentIndex",1)
            assert pane.property("studioPage")==0
            r=pane.property("studioResult").toVariant();assert r["filtered"]==r["counts"]["changed"]
            import tempfile
            from unittest.mock import patch
            with tempfile.TemporaryDirectory() as tmp:
                path=str(Path(tmp)/"pairs.csv")
                with patch("xtrust.ui.quick.QFileDialog.getSaveFileName",return_value=(path,"")):
                    click("studioExportPairs")
                assert Path(path).exists()
            setp("studioSource","currentIndex",1)
            setp("studioOutput","currentIndex",0)
            setp("studioFilter","currentIndex",0)
        elif phase==3:
            r=obj("preprocessingPane").property("studioResult").toVariant()
            assert r["source"]=="category" and r["output"].startswith("category__cat_")
            assert not r["scalar_pair"] and r["counts"]["derived"]==r["total"]
            # Screenshot is optional local visual inspection evidence; not a user artifact.
            if os.environ.get("G11_SCREENSHOT"):
                panel=obj("studioPairedPanel");content=obj("preprocessingPane").property("contentItem")
                content.setProperty("contentY",max(0,panel.mapToItem(content,0,0).y()))
                app.processEvents();root.grabWindow().save(os.environ["G11_SCREENSHOT"])
            root.setProperty("dark",False);click("toggleStudioLanguage")
            root.setProperty("width",1280);root.setProperty("height",900)
        elif phase==4:
            assert bridge.workflowStatus["prep"]=="CURRENT",bridge.workflowStatus
            assert obj("prepTarget").property("currentIndex")==5
            assert obj("preprocessingWorkflowMode").property("currentIndex")==2
            setp("studioSource","currentIndex",0)
            setp("studioOutput","currentIndex",0)
            setp("studioFilter","currentIndex",0)
        elif phase==5:
            r=obj("preprocessingPane").property("studioResult").toVariant()
            assert r["scalar_pair"] and r["histogram"]
            if os.environ.get("G11_CHART_SCREENSHOT"):
                chart=obj("studioHistogramBefore");content=obj("preprocessingPane").property("contentItem")
                content.setProperty("contentY",max(0,chart.mapToItem(content,0,0).y()-30))
                app.processEvents();root.grabWindow().save(os.environ["G11_CHART_SCREENSHOT"])
            setp("preprocessingPane","tab",1)
            click("prepStepRemove1")
            assert bridge.workflowStatus["prep"]=="STALE"
            assert bridge.studioComparison(0,"x","all",0)["error"]
            print("G11 STUDIO FILTER + LINEAGE + PAIRED EXPORT + STALE QML PASS");app.exit(0)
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
