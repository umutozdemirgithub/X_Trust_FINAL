"""HF02 real QML feature selection and fitted schema gate."""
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
td=tempfile.TemporaryDirectory();out=Path(td.name)/"comparison.json";state={"phase":0}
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
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        n=state["phase"]
        if n==0:
            assert bridge.profile["rows"]==160
            root.setProperty("rolesPage",True)
            obj("prepTarget").setProperty("currentIndex",4)
            obj("prepIdentifier").setProperty("currentIndex",1)
            assert QMetaObject.invokeMethod(obj("prepIdentifier"),"activated", __import__('PySide6.QtCore',fromlist=['Q_ARG']).Q_ARG(int,1))
            state["phase"]=1
        elif n==1:
            assert not obj("featureChoice0").property("enabled")
            assert not obj("featureChoice3").property("enabled")
            click("featureClearAll")
            state["phase"]=2
        elif n==2:
            assert not obj("runPreprocessing").property("enabled")
            click("featureSelectAll")
            state["phase"]=3
        elif n==3:
            assert obj("featureChoice1").property("checked")
            assert QMetaObject.invokeMethod(obj("featureChoice2"),"click")
            state["phase"]=4
        elif n==4:
            assert not obj("featureChoice2").property("checked")
            root.setProperty("rolesPage",False);root.setProperty("prepPage",True)
            click("runPreprocessing");state["phase"]=5
        elif n==5:
            m=bridge.prepSummary
            assert m,bridge.prepError
            assert m["identifier_column"]=="Temperature",m
            assert m["output_columns"]==["Irradiance","Power"],m
            root.setProperty("prepPage",False);root.setProperty("modelPage",True)
            state["phase"]=6
        else:
            assert "Irradiance" in obj("fittedFeatureSummary").property("text")
            assert "Temperature" not in obj("fittedFeatureSummary").property("text")
            print("HF02 FEATURE SELECTION QML SMOKE PASS");app.exit(0)
    except Exception:
        import traceback;traceback.print_exc();app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(120000,lambda:app.exit(2))
code=app.exec()
for w in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker,bridge.model_worker):
    if w:w.requestInterruption();w.wait()
td.cleanup();del root;del engine;sys.exit(code)
