"""Actual QML buttons, async fit/save/validation/apply, mock only file dialog selection."""
import csv,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QObject,QUrl,QTimer,QMetaObject
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv);bridge=Bridge();engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():sys.exit(1)
root=engine.rootObjects()[0];root.setProperty("width",1440);root.setProperty("height",900)
td=tempfile.TemporaryDirectory();fit=Path(td.name)/"fitted.json";folds=Path(td.name)/"folds.json";output=Path(td.name)/"new.csv"
state={"phase":0}
def obj(n):return root.findChild(QObject,n)
def click(n):assert QMetaObject.invokeMethod(obj(n),"clicked")
def add(j,m):
    obj("prepFeature").setProperty("currentIndex",j)
    keys=obj("preprocessingPane").property("visibleMethods").toVariant()
    obj("prepMethod").setProperty("currentIndex",next(i for i,v in enumerate(keys) if v[0]==m))
    assert obj("prepAdd").property("enabled"),m;click("prepAdd")
def check():
    try:
        if bridge.busy or bridge.prepBusy:return
        p=state["phase"]
        if p==0:
            assert bridge.profile["rows"]==80
            root.setProperty("prepPage",True);pane=obj("preprocessingPane");pane.setProperty("tab",1)
            obj("prepTarget").setProperty("currentIndex",7);obj("prepMode").setProperty("currentIndex",3);obj("prepTimestamp").setProperty("currentIndex",1)
            obj("prepPredictor").setProperty("currentIndex",3);obj("prepPredictor2").setProperty("currentIndex",5)
            add(2,"knn");add(2,"standard");add(5,"onehot")
            click("runPreprocessing");state["phase"]=1
        elif p==1:
            m=bridge.prepSummary
            assert m and m["timestamps_verified"],(bridge.prepError,m)
            assert m["steps"][0]["predictors"]==["Y","Z"]
            assert m["counts"]=={"train":56,"validation":12,"test":12}
            obj("preprocessingPane").setProperty("tab",4)
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(fit),"JSON")):click("saveFitted")
            state["phase"]=2
        elif p==2:
            assert fit.exists(),bridge.labSummary
            assert bridge.labSummary["kind"]=="saved"
            obj("cvMode").setProperty("currentIndex",3);obj("cvK").setProperty("currentIndex",2);obj("cvGap").setProperty("currentIndex",1);obj("cvTime").setProperty("currentIndex",1)
            click("createValidation");state["phase"]=3
        elif p==3:
            assert bridge.validationReady,bridge.labSummary
            assert len(bridge.labSummary["folds"])==4
            with patch.object(QFileDialog,"getSaveFileName",return_value=(str(folds),"JSON")):click("exportValidation")
            assert json.loads(folds.read_text(encoding="utf-8"))["outer_training_rows"]==56
            assert bridge.workflowStatus["validation"] == "CURRENT"
            obj("cvGap").setProperty("currentIndex",2)
            assert bridge.workflowStatus["validation"] == "STALE"
            assert not bridge.validationReady and not obj("exportValidation").property("enabled")
            with patch.object(QFileDialog,"getSaveFileName",side_effect=AssertionError("stale fold export opened dialog")):
                assert not bridge.exportValidation(False)
            bridge.load(QUrl.fromLocalFile(str(base/"SCIENTIFIC_PIPELINE_NEW_DATA.csv")));state["phase"]=4
        elif p==4:
            assert bridge.profile["rows"]==6 and not bridge.prepSummary and not bridge.validationReady
            obj("preprocessingPane").setProperty("tab",4)
            with patch.object(QFileDialog,"getOpenFileName",return_value=(str(fit),"JSON")),patch.object(QFileDialog,"getSaveFileName",return_value=(str(output),"CSV")):click("applyFitted")
            state["phase"]=5
        else:
            assert bridge.labSummary.get("refit") is False,bridge.labSummary
            with output.open(encoding="utf-8-sig") as f:header,*rows=list(csv.reader(f))
            assert len(rows)==6 and "Class" not in header and rows[0][header.index("Category__unknown")]=="1"
            root.setProperty("dark",False);root.setProperty("turkish",True)
            print("FITTED PIPELINE AND VALIDATION QML SMOKE PASS");app.exit(0)
    except Exception as exc:
        print("FITTED PIPELINE AND VALIDATION QML SMOKE FAIL:",repr(exc));app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"SCIENTIFIC_PIPELINE_DEMO.csv")))
timer=QTimer();timer.timeout.connect(check);timer.start(400);QTimer.singleShot(45000,lambda:app.exit(2))
code=app.exec()
for worker in (bridge.worker,bridge.prep_worker,bridge.science_worker,bridge.lab_worker):
    if worker:worker.wait()
td.cleanup();del root;del engine;sys.exit(code)
