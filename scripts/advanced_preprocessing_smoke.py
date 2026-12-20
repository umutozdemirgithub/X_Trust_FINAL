"""Exercise actual advanced QML controls and async computation."""
import sys
import tempfile
import json
from unittest.mock import patch
from pathlib import Path
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv);bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():sys.exit(1)
root=engine.rootObjects()[0]
root.setProperty("width",1440);root.setProperty("height",900)
state={"phase":0}
def obj(name):return root.findChild(QObject,name)
def add(feature,method):
    obj("prepFeature").setProperty("currentIndex",feature)
    keys=obj("preprocessingPane").property("visibleMethods").toVariant()
    obj("prepMethod").setProperty("currentIndex",next(i for i,v in enumerate(keys) if v[0]==method))
    assert obj("prepAdd").property("enabled"),method
    assert QMetaObject.invokeMethod(obj("prepAdd"),"clicked")
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        if state["phase"]==0:
            assert bridge.profile["rows"]==60
            root.setProperty("prepPage",True)
            obj("prepTarget").setProperty("currentIndex",6)
            obj("prepMode").setProperty("currentIndex",2)
            pane=obj("preprocessingPane");pane.setProperty("tab",1)
            obj("prepPredictor").setProperty("currentIndex",3)
            add(1,"knn");add(1,"boxcox");add(2,"yeojohnson")
            assert QMetaObject.invokeMethod(obj("runPreprocessing"),"clicked")
            state["phase"]=1
        elif state["phase"]==1:
            m=bridge.prepSummary
            assert m and m["split_mode"]=="stratified",(bridge.prepError,m)
            assert [v["method"] for v in m["steps"]]==["knn","boxcox","yeojohnson"]
            assert all(set(v)=={"A","B"} for v in m["class_counts"].values())
            assert m["train_distributions"] and m["advisor_train_only"]
            obj("preprocessingPane").setProperty("tab",2)
            state["phase"]=2
        elif state["phase"]==2:
            obj("preprocessingPane").setProperty("tab",3)
            assert QMetaObject.invokeMethod(obj("copyPrepManifest"),"clicked")
            state["phase"]=3
        elif state["phase"]==3:
            pane=obj("preprocessingPane");pane.setProperty("tab",1)
            with tempfile.TemporaryDirectory() as td:
                path=str(Path(td)/"draft.json")
                with patch.object(QFileDialog,"getSaveFileName",return_value=(path,"JSON (*.json)")):
                    assert QMetaObject.invokeMethod(obj("savePrepDraft"),"clicked")
                assert Path(path).exists(),pane.property("feedback")
                assert json.loads(Path(path).read_text(encoding="utf-8"))["steps"][0]["method"]=="knn"
                pane.setProperty("steps",[])
                with patch.object(QFileDialog,"getOpenFileName",return_value=(path,"JSON (*.json)")):
                    assert QMetaObject.invokeMethod(obj("loadPrepDraft"),"clicked")
                assert len(pane.property("steps"))==3
                assert pane.property("dirty")
            pane.setProperty("steps",[])
            obj("prepMode").setProperty("currentIndex",1)
            add(4,"interpolate")
            assert QMetaObject.invokeMethod(obj("runPreprocessing"),"clicked")
            state["phase"]=4
        else:
            m=bridge.prepSummary
            assert m and m["retrospective_future_values"],(bridge.prepError,m)
            assert m["steps"][0]["method"]=="interpolate"
            obj("preprocessingPane").setProperty("tab",3)
            root.setProperty("dark",False);root.setProperty("turkish",True)
            print("ADVANCED PREPROCESSING QML SMOKE PASS");app.exit(0)
    except Exception as exc:
        print("ADVANCED PREPROCESSING QML SMOKE FAIL:",repr(exc));app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"ADVANCED_PREPROCESSING_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(450)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
if bridge.worker:bridge.worker.requestInterruption();bridge.worker.wait()
if bridge.prep_worker:bridge.prep_worker.wait()
if bridge.science_worker:bridge.science_worker.wait()
del root;del engine;sys.exit(code)
