"""Windows Qt integration: use shared roles and independent Training route, then
train regression, classification and Sequence Arena. No external dataset."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QObject, QUrl, QMetaObject, QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv)
bridge=Bridge()
engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
base=Path(__file__).resolve().parents[1]
engine.load(str(base/"src/xtrust/ui/Studio.qml"))
assert engine.rootObjects()
root=engine.rootObjects()[0]
root.setProperty("width",1440)
root.setProperty("height",900)
root.show()
QTest.qWait(300)


def obj(name):
    direct=root.findChild(QObject,name)
    if direct is not None:return direct
    def visit(item):
        if item.objectName()==name:return item
        for child in item.childItems():
            found=visit(child)
            if found is not None:return found
        return None
    result=visit(root.contentItem())
    assert result is not None,name
    return result


def wait_until(predicate, timeout_ms=180000):
    if predicate():return
    loop=QEventLoop()
    monitor=QTimer();monitor.setInterval(100)
    monitor.timeout.connect(lambda: loop.quit() if predicate() else None)
    deadline=QTimer();deadline.setSingleShot(True);deadline.timeout.connect(loop.quit)
    monitor.start();deadline.start(timeout_ms)
    loop.exec()
    monitor.stop();deadline.stop()
    if not predicate():raise AssertionError("Timeout waiting for workflow")


def click(name):
    item=obj(name)
    assert item.property("enabled") and item.property("visible"),name
    assert QMetaObject.invokeMethod(item,"clicked")


def prepare(task):
    source=base/("CNN_REGRESSION_DEMO.csv" if task=="regression" else "CNN_CLASSIFICATION_DEMO.csv")
    bridge.load(QUrl.fromLocalFile(str(source)))
    wait_until(lambda:not bridge.busy)
    assert bridge.profile.get("rows")==600,bridge.status
    root.setProperty("cnnPage",False)
    root.setProperty("modelPage",False)
    root.setProperty("rolesPage",True)
    obj("prepTarget").setProperty("currentIndex",4)
    obj("prepTimestamp").setProperty("currentIndex",1)
    root.setProperty("rolesPage",False)
    root.setProperty("modelPage",True)
    obj("modelPane").setProperty("tab",0)
    obj("modelTask").setProperty("currentIndex",0 if task=="regression" else 1)
    alg=obj("modelAlgorithm")
    alg.setProperty("currentIndex",alg.property("count")-1)
    QTest.qWait(250)
    assert obj("cnnParameterPanel").property("visible")
    field=obj("cnnParam_epochs")
    field.setProperty("text","2")
    assert QMetaObject.invokeMethod(field,"editingFinished")
    click("continueTraining")
    assert root.property("cnnPage")
    assert obj("cnnTrainingPane").property("target")==3
    assert obj("cnnTrainingPane").property("timestamp")==0
    assert obj("cnnTrainingPane").property("rolesReady")
    assert not obj("runCNN").property("enabled"),"Independent test confirmation bypass"
    return source


def run(arena=False):
    click("assessCNN")
    assert obj("cnnConfirm").property("enabled"), "CNN audit did not permit approval"
    obj("cnnAuditReason").setProperty("text","Synthetic sequence fixture: audit warnings reviewed")
    obj("cnnConfirm").setProperty("checked",True)
    pane = obj("cnnTrainingPane")
    print("CNN ROLE DIAGNOSTIC:", {key: pane.property(key) for key in ("target", "timestamp", "group", "rolesReady", "validFeatures")}, flush=True)
    features = pane.property("validFeatures")
    if hasattr(features, "toVariant"):
        features = features.toVariant()
    assert list(features) == [1, 2], features
    click("runCNN")
    wait_until(lambda:not bridge.cnnBusy)
    assert bridge.workflowStatus["cnn"]=="CURRENT",bridge.cnnReport
    result=json.loads(bridge.cnnReport)
    assert result["manifest"]["target"]=="Target"
    assert result["manifest"]["features"]==["Sensor_A","Sensor_B"]
    assert result["manifest"]["timestamp"]=="Timestamp"
    assert result["provenance"]["source_sha256"]==bridge.profile["sha256"]
    assert result["folds"]
    current=[a for a in bridge.modelCandidates if a["status"]=="CURRENT"]
    assert len(current)==(4 if arena else 1),bridge.modelCandidates
    assert all(a["evaluation_scope"]=="independent_test" and not a["validation_evidence_current"] for a in current)
    assert {a["candidate_id"] for a in current}==set(result["provenance"]["candidate_ids"])
    if arena:
        assert len(bridge.cnnRanking)==4
    else:
        assert not bridge.cnnRanking and result["folds"][0]["tensor_shapes"]
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"cnn.json"
        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(path),"JSON")):
            assert bridge.exportCNN()==str(path)
        assert json.loads(path.read_text(encoding="utf-8"))["provenance"]==result["provenance"]
    seed=obj("cnnSeed")
    seed.setProperty("value",seed.property("value")+1)
    assert bridge.workflowStatus["cnn"]=="STALE"
    with patch.object(QFileDialog,"getSaveFileName",side_effect=AssertionError("stale export")):
        assert not bridge.exportCNN()
    print("CNN WORKFLOW PASS:",result["manifest"]["task"],"arena="+str(arena),flush=True)


try:
    prepare("regression")
    run()
    prepare("classification")
    run()
    # Sequence Arena uses the same CNN parameters and shared roles. Invoke
    # the actual root navigation function, then verify the arena result schema.
    root.setProperty("cnnPage",False)
    root.setProperty("modelPage",True)
    root.setProperty("arenaPage",True)
    obj("modelPane").setProperty("tab",0)
    click("openSequenceArena")
    assert root.property("arenaPage") and root.property("cnnPage")
    run(arena=True)
    root.setProperty("dark",False)
    root.setProperty("turkish",True)
    QTest.qWait(200)
    print("HF05 CNN / SEQUENCE ARENA QML PASS",flush=True)
finally:
    for worker in (bridge.worker,bridge.science_worker,bridge.prep_worker,bridge.model_worker,bridge.lab_worker,bridge.cnn_worker):
        if worker is not None:
            worker.requestInterruption()
            worker.wait()
    del root
    del engine
