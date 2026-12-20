"""Exercise real CSV data, central roles, multi-target async worker and registry export."""
import csv
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QUrl, QObject
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from xtrust.ui.quick import Bridge

app=QApplication(sys.argv)
bridge=Bridge()
engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty("backend",bridge)
engine.load(str(Path(__file__).resolve().parents[1]/"src/xtrust/ui/Studio.qml"))
assert engine.rootObjects()
root=engine.rootObjects()[0]
def until(fn):
    for i in range(2400):
        if fn(): return
        QTest.qWait(50)
    raise AssertionError("Timeout")
try:
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/"multi.csv"
        with source.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["x","a","b"])
            w.writerows((i,2*i,3*i) for i in range(40))
        bridge.load(QUrl.fromLocalFile(str(source)))
        until(lambda:not bridge.busy)
        assert bridge.profile["rows"]==40
        # Set the raw target in the actual page; publish the central roles, not a
        # mock. Use the same exposed multi-target start slot as QML.
        root.setProperty("rolesPage",True)
        root.findChild(QObject,"prepTarget").setProperty("currentIndex",2)
        QTest.qWait(100)
        bridge.publishDataRoles(bridge.profile["sha256"],1,[0,2],-1,-1,-1)
        audit=bridge.assessMultiTarget(["x"],["a","b"],[])
        assert audit.get("assessment_id"),audit
        assert not any(i["level"]=="BLOCKER" for i in audit["issues"]),audit
        bridge.runMultiTarget(["x"],["a","b"],"multioutput_regression","linear",[],audit["assessment_id"],"Synthetic linear fixture: expected correlation reviewed")
        until(lambda:not bridge.prepBusy)
        assert bridge.labSummary.get("validation_mode")=="random_holdout_75_25",bridge.labSummary
        assert bridge.labSummary["per_target"][0]["MAE"]<1e-8
        rows=bridge.modelCandidates
        assert len(rows)==1 and rows[0]["status"]=="CURRENT",rows
        assert rows[0]["evaluation_scope"]=="exploratory" and not rows[0]["validation_evidence_current"]
        assert rows[0]["candidate_id"] in bridge.labSummary["provenance"]["candidate_ids"]
        root.setProperty("rolesPage",False);root.setProperty("modelPage",True)
        root.findChild(QObject,"modelPane").setProperty("tab",6)
        QTest.qWait(100)
        assert root.findChild(QObject,"candidateRegistryPanel").property("visible")
        path=Path(tmp)/"registry.json"
        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(path),"JSON")):
            assert bridge.exportCandidates(False)=="Candidate registry saved"
        assert json.loads(path.read_text(encoding="utf-8"))["candidates"][0]["candidate_id"]==rows[0]["candidate_id"]
        bridge.updateWorkflow("multi","edited")
        assert bridge.modelCandidates[0]["status"]=="STALE"
    print("HF06-H MULTI-TARGET CANDIDATE QML/BRIDGE PASS",flush=True)
finally:
    for worker in (bridge.worker,bridge.science_worker,bridge.prep_worker,bridge.model_worker,bridge.lab_worker,bridge.cnn_worker):
        if worker is not None:worker.requestInterruption();worker.wait()
    del root;del engine
