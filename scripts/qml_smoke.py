"""Local Qt runtime gate: load the real QML, import demo, verify profile."""
import sys
from pathlib import Path
from PySide6.QtCore import QUrl, QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from xtrust.ui.quick import Bridge

app = QApplication(sys.argv)
bridge = Bridge()
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty('backend', bridge)
engine.load(str(Path(__file__).resolve().parents[1] / 'src/xtrust/ui/Studio.qml'))
if not engine.rootObjects():
    sys.exit(1)

root = engine.rootObjects()[0]
root.setProperty("overviewPage", False)  # The wave is on Data Hub, not Overview.
app.processEvents()
wave = root.findChild(__import__("PySide6.QtCore", fromlist=["QObject"]).QObject, "auroraWave")
if wave is None or not root.setProperty("effects", False) or wave.property("visible"):
    sys.exit(3)
if not root.setProperty("effects", True) or not wave.property("visible"):
    sys.exit(4)

def check():
    if bridge.busy:
        return
    p = bridge.profile
    ok = p.get('rows') == 6 and len(p.get('columns', [])) == 5 and sum(p.get('missing', [])) == 1 and p.get('duplicates') == 1
    print('QML DEMO SMOKE ' + ('PASS' if ok else 'FAIL'))
    app.exit(0 if ok else 1)

bridge.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1] / 'DATA_HUB_DEMO.csv')))
timer = QTimer()
timer.timeout.connect(check)
timer.start(100)
QTimer.singleShot(35000, lambda: app.exit(2))
code = app.exec()
if bridge.worker:
    bridge.worker.requestInterruption()
    bridge.worker.wait()
del root
del engine
sys.exit(code)
