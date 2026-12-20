"""Render actual QML plot, inspect hit targets, expand, export PNG, switch theme."""
import sys
import struct
import tempfile
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, QTimer, QMetaObject, Q_RETURN_ARG, Q_ARG
from PySide6.QtWidgets import QApplication, QFileDialog
from unittest.mock import patch
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from xtrust.ui.quick import Bridge
from xtrust.ui.chart_export import write_chart_png

app=QApplication(sys.argv)
bridge=Bridge()
engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():
    sys.exit(1)
root=engine.rootObjects()[0]
root.setProperty("width",1440)
root.setProperty("height",900)
state={"phase":0}
def visible_plot(kind):
    return next(i for i in root.findChildren(QObject,"scientificPlot") if i.property("visible") and i.property("kind")==kind)
def obj(n):return root.findChild(QObject,n)
def click(n):
    assert obj(n).property("enabled"),n
    assert QMetaObject.invokeMethod(obj(n),"clicked")
def check():
    try:
        phase=state["phase"]
        if bridge.busy or bridge.scienceBusy or bridge.prepBusy:
            return
        if phase==0:
            assert bridge.profile.get("rows")==160
            root.setProperty("rolesPage",True)
            obj("prepTarget").setProperty("currentIndex",4)
            click("continueDataAnalysis")
            state["phase"]=-10
            return
        elif phase==-10:
            if bridge.scienceBusy or bridge.workflowStatus.get("analysis_preview")!="CURRENT":return
            click("continuePreprocessing");click("runPreprocessing");state["phase"]=-2
        elif phase==-2:
            assert bridge.prepSummary,bridge.prepError
            click("approvePipeline");obj("cvMode").setProperty("currentIndex",0);obj("cvK").setProperty("currentIndex",1)
            click("createValidation");state["phase"]=-1
        elif phase==-1:
            assert bridge.validationReady;click("approveValidation")
            root.setProperty("prepPage",False);root.setProperty("sciencePage",True)
            obj("scienceVariableA").setProperty("currentIndex",1)
            obj("scienceVariableB").setProperty("currentIndex",3)
            click("runScience");state["phase"]=1
        elif phase==1:
            assert bridge.science.get("chartMeta"),bridge.scienceError
            root.setProperty("scienceTab",3)
            state["phase"]=2
        elif phase==2:
            scatter=visible_plot("scatter")
            hits=scatter.property("hits").toVariant()
            assert len(hits)==len(bridge.science["charts"]["scatter"]) and hits
            h=hits[0]
            assert QMetaObject.invokeMethod(scatter,"selectAt",Q_ARG("QVariant",h["x"]),Q_ARG("QVariant",h["y"]))
            assert scatter.property("selected").toVariant()["caption"]
            heat=visible_plot("heat")
            assert len(heat.property("hits").toVariant())==len(bridge.science["matrixLabels"])**2
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/"plot.png"
                url=QMetaObject.invokeMethod(scatter,"pngData",Q_RETURN_ARG("QVariant"))
                write_chart_png(path,url)
                width,height=struct.unpack(">II",path.read_bytes()[16:24])
                assert width>500 and height>300
            state["height"]=scatter.property("height")
            scatter.setProperty("expanded",True)
            state["phase"]=3
        elif phase==3:
            scatter=visible_plot("scatter")
            assert scatter.property("height")>state["height"]
            scatter.setProperty("expanded",False)
            root.setProperty("dark",False)
            click("toggleStudioLanguage")
            root.setProperty("scienceTab",2)
            state["phase"]=4
        else:
            hist=visible_plot("bar")
            assert len(hist.property("hits").toVariant())==len(bridge.science["charts"]["hist"])
            assert hist.property("heading")=="Histogram"
            assert bridge.workflowStatus["science"]=="CURRENT"
            assert hist.property("exportReady")
            run_id=hist.property("runId")
            assert bridge._chart_current("science",run_id)
            root.findChild(QObject,"scienceVariableA").setProperty("currentIndex",2)
            assert bridge.workflowStatus["science"]=="STALE"
            assert not hist.property("exportReady")
            assert not bridge._chart_current("science",run_id)
            assert not bridge.copyScientificReport(False)
            print("ADVANCED CHART QML SMOKE PASS")
            app.exit(0)
    except Exception as exc:
        print("ADVANCED CHART QML SMOKE FAIL:",repr(exc))
        app.exit(1)
bridge.load(QUrl.fromLocalFile(str(base/"MODEL_REGRESSION_DEMO.csv")))
timer=QTimer()
timer.timeout.connect(check)
timer.start(400)
QTimer.singleShot(40000,lambda:app.exit(2))
code=app.exec()
if bridge.worker:
    bridge.worker.requestInterruption()
    bridge.worker.wait()
if bridge.science_worker:
    bridge.science_worker.wait()
del root
del engine
sys.exit(code)
