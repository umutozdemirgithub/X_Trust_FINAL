"""Qt runtime gate for actual preprocessing navigation, controls, async run, preview, export."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from xtrust.ui.quick import Bridge
from xtrust.application.preprocessing import export_bundle

app=QApplication(sys.argv)
bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():sys.exit(1)
root=engine.rootObjects()[0]
root.setProperty("width",1440);root.setProperty("height",900)
source=base/"SCIENTIFIC_VISUAL_DEMO.csv"
digest=hashlib.sha256(source.read_bytes()).hexdigest()
state={"phase":0}
def obj(name):return root.findChild(QObject,name)
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        if state["phase"]==0:
            assert bridge.profile.get("rows")==362
            root.setProperty("prepPage",True)
            obj("prepTarget").setProperty("currentIndex",4)
            obj("prepDedup").setProperty("checked",True)
            pane=obj("preprocessingPane");pane.setProperty("tab",1)
            feature,method=obj("prepFeature"),obj("prepMethod")
            feature.setProperty("currentIndex",1);method.setProperty("currentIndex",1)
            assert QMetaObject.invokeMethod(obj("prepAdd"),"clicked")
            method.setProperty("currentIndex",3)
            assert QMetaObject.invokeMethod(obj("prepAdd"),"clicked")
            feature.setProperty("currentIndex",6);keys=pane.property("visibleMethods").toVariant();method.setProperty("currentIndex",next(i for i,v in enumerate(keys) if v[0]=="onehot"))
            assert QMetaObject.invokeMethod(obj("prepAdd"),"clicked")
            assert QMetaObject.invokeMethod(obj("runPreprocessing"),"clicked")
            assert bridge.prepBusy or bridge.prepSummary
            state["phase"]=1
        elif state["phase"]==1:
            m=bridge.prepSummary
            assert m and len(m["steps"])==3,(bridge.prepError,m)
            assert m["target"]=="Power" and m["removed_exact_duplicates"]==2
            assert sum(m["counts"].values())==360 and m["cross_partition_raw_groups"]==0
            assert m["fit_scope"]=="train_only"
            pane=obj("preprocessingPane")
            pane.setProperty("tab",2)
            before=bridge.prepBefore("train",0);after=bridge.prepPreview("train",0)
            assert before["rows"][0][0]==after["rows"][0][0]
            assert len(after["columns"])>len(before["columns"])
            assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
            pane.setProperty("before",True)
            state["phase"]=2
        elif state["phase"]==2:
            pane=obj("preprocessingPane");pane.setProperty("before",False);pane.setProperty("tab",3)
            assert QMetaObject.invokeMethod(obj("copyPrepManifest"),"clicked")
            assert json.loads(QApplication.clipboard().text())["source_sha256"]==digest
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"test.zip";export_bundle(bridge.prep_result,p)
                with ZipFile(p) as z:assert z.testzip() is None and "train.csv" in z.namelist()
            root.setProperty("dark",False);root.setProperty("turkish",True)
            root.setProperty("effects",False);assert not obj("prepAuroraWave").property("visible")
            root.setProperty("effects",True);assert obj("prepAuroraWave").property("visible")
            root.setProperty("prepPage",False)
            bridge.load(QUrl.fromLocalFile(str(base/"DATA_HUB_DEMO.csv")))
            state["phase"]=3
        else:
            assert bridge.profile["rows"]==6 and not bridge.prepSummary
            assert not obj("preprocessingPane").property("steps").toVariant()
            print("PREPROCESSING QML SMOKE PASS");app.exit(0)
    except Exception as exc:
        print("PREPROCESSING QML SMOKE FAIL:",repr(exc));app.exit(1)
bridge.load(QUrl.fromLocalFile(str(source)))
timer=QTimer();timer.timeout.connect(check);timer.start(350)
QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
if bridge.worker:bridge.worker.requestInterruption();bridge.worker.wait()
if bridge.prep_worker:bridge.prep_worker.wait()
if bridge.science_worker:bridge.science_worker.wait()
del root;del engine;sys.exit(code)
