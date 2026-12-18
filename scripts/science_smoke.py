"""Actual QML engine gate: dataset, inline workspace, all tabs, copy and themes."""
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, QTimer, QMetaObject, Q_ARG
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge

app = QApplication(sys.argv)
bridge = Bridge()
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend", bridge)
base = Path(__file__).resolve().parents[1]
engine.load(str(base / "src/xtrust/ui/Studio.qml"))
if not engine.rootObjects():
    sys.exit(1)
root = engine.rootObjects()[0]
state = {"phase": 0, "tab": 0}

def check():
    try:
        if state["phase"] == 0:
            if bridge.busy:
                return
            assert bridge.profile.get("rows") == 6
            root.setProperty("sciencePage", True)
            a=root.findChild(QObject,"scienceVariableA")
            b=root.findChild(QObject,"scienceVariableB")
            a.setProperty("currentIndex",1)
            b.setProperty("currentIndex",3)
            # Invoke the actual QML Calculate button signal.
            run=root.findChild(QObject,"runScience")
            assert QMetaObject.invokeMethod(run,"clicked")
            assert bridge.scienceBusy or bridge.science
            state["phase"]=1
        elif state["phase"] == 1:
            if bridge.scienceBusy:
                return
            assert bridge.science["statistics"]["missing"] == 1
            assert bridge.science["advice"][0][0] == "Missing cells"
            root.setProperty("scienceTab",state["tab"])
            state["phase"]=2
        else:
            if state["tab"] == 7:
                report=root.findChild(QObject,"scienceReportText")
                assert "Scientific report" in report.property("text")
                copy=root.findChild(QObject,"copyScienceReport")
                assert QMetaObject.invokeMethod(copy,"clicked")
                assert QApplication.clipboard().text() == bridge.reportText(False)
                root.setProperty("turkish",True)
                root.setProperty("dark",False)
                assert QMetaObject.invokeMethod(copy,"clicked")
                assert "Bilimsel rapor" in QApplication.clipboard().text()
                root.setProperty("sciencePage",False)
                assert root.findChild(QObject,"auroraWave").property("visible")
                print("SCIENTIFIC DASHBOARD QML SMOKE PASS")
                app.exit(0)
            else:
                state["tab"]+=1
                state["phase"]=1
    except Exception as exc:
        print("SCIENTIFIC DASHBOARD QML SMOKE FAIL:",repr(exc))
        app.exit(1)

bridge.load(QUrl.fromLocalFile(str(base/"DATA_HUB_DEMO.csv")))
timer=QTimer()
timer.timeout.connect(check)
timer.start(160)
QTimer.singleShot(40000,lambda:app.exit(2))
code=app.exec()
if bridge.worker:
    bridge.worker.requestInterruption()
    bridge.worker.wait()
if bridge.science_worker:
    bridge.science_worker.wait()
# Destroy the QML engine before context objects.
del root
del engine
sys.exit(code)
