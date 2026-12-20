"""No-fit model readiness, exact locked protocol and READY handoff."""
from copy import deepcopy
import pytest
from test_model_training import load
from test_hf06_h_candidate_registry import request, experiment, finish
from xtrust.application.preprocessing import plan_validation
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.application.model_selection import ManualSelection, preflight, locked_selection_protocol
from xtrust.application.unified_catalog import unified_specs
from xtrust.application.candidate_registry import CandidateRegistry
from xtrust.application.workflow import Workflow

def fixture(task="regression",mode="kfold",k=3):
    rows,p=load(task)
    plan=plan_validation(rows,p,mode,k,42)
    return p,LockedProtocol.from_prepared(p).with_validation(plan)

def check(task="regression",mode="kfold",name="ridge",params=None,**kwargs):
    p,l=fixture(task,mode)
    request=dict(task=task,mode=mode,models=[dict(name=name,params=params or {})],k=3,seed=42,gap=0)
    request.update(kwargs)
    return preflight(p,l,**request)

def test_train_only_no_fit(monkeypatch):
    p,l=fixture()
    original=preflight(p,l,"regression",[{"name":"ridge"}],"kfold",3,42,0)
    # Membership unchanged; any accidental evaluation feature or target reader fails.
    for key in ("validation","test"):
        p.partitions[key]=[(i,None) for i,_ in p.partitions[key]]
    from sklearn.linear_model import Ridge
    monkeypatch.setattr(Ridge,"fit",lambda *a,**k:pytest.fail("Fit attempted in selection"))
    assert preflight(p,l,"regression",[{"name":"ridge"}],"kfold",3,42,0)==original
    assert original["scope"]=="outer_train_only" and original["runtime_checks_required"]
    assert original["training_folds"]==3
    assert locked_selection_protocol(l)["validation_id"]==l.validation_id

@pytest.mark.parametrize("args",[
    {"seed":43},{"k":4},{"gap":1,"mode":"walk"},{"mode":"stratified"},
    {"models":[{"name":"cnn"}]},{"models":[{"name":"logistic"}]},
    {"models":[{"name":"ridge","params":{"alpha":-1}}]},
    {"models":[{"name":"lgbm","params":{"max_depth":2,"num_leaves":20}}]},
    {"models":[{"name":"ridge"},{"name":"ridge"}],"comparison":True,"metrics":["MAE"]},
    {"comparison":True,"metrics":["bogus"]},{"comparison":True,"metrics":["MAE","MAE"]},
    {"mode":"test","comparison":True,"metrics":["MAE"]},
])
def test_invalid_selection(args):
    # Use one locked plan; deliberately vary the requested settings.
    p,l=fixture()
    inputs=dict(task="regression",mode="kfold",k=3,seed=42,gap=0,models=[{"name":"ridge"}])
    inputs.update(args)
    with pytest.raises(ValueError):preflight(p,l,**inputs)

def test_classification_and_imbalance():
    r=check("classification","stratified","logistic")
    assert r["classes"]==2
    with pytest.raises(ValueError,match="weights"):
        check("classification","stratified","knn",{"imbalance":{"method":"class_weight"}})
    with pytest.raises(ValueError,match="combine"):
        check("classification","stratified","logistic",{"class_weight":"balanced","imbalance":{"method":"random_over"}})
    with pytest.raises(ValueError,match="SMOTENC"):
        check("classification","stratified","logistic",{"imbalance":{"method":"smotenc"}})

@pytest.mark.parametrize("task,count",[("regression",19),("classification",16)])
def test_catalog_complete(task,count):
    specs=unified_specs(task)
    assert len(specs)==count and len({s["key"] for s in specs})==count
    assert all(s["category"] and s["task"]==task for s in specs)
    assert specs[-1]["sequence_required"] and not specs[-1]["comparison_supported"]
    assert next(s for s in specs if s["key"]=="mlp")["category"]=="neural"

def test_ready_idempotent_handoff_and_no_artifact():
    wf=Workflow();reg=CandidateRegistry(); selection=ManualSelection()
    run=selection.stage(request(),{"scope":"outer_train_only"},reg,wf)
    assert selection.stage(request(),{},reg,wf)["run_id"]==run["run_id"]
    assert len(reg.snapshot(wf))==1 and reg.snapshot(wf)[0]["status"]=="READY"
    assert not reg.snapshot(wf)[0]["validation_evidence_current"]
    snapshot=selection.snapshot(wf);snapshot["model"]["candidate_ids"].clear()
    assert selection.snapshot(wf)["model"]["candidate_ids"]
    assert selection.take(request(),reg,wf)["run_id"]==run["run_id"]
    assert not selection.snapshot(wf)
    reg.queue(run,wf);wf.start("model");reg.start(run,wf)
    finish(reg,wf,run,experiment(run))
    assert reg.snapshot(wf)[0]["validation_evidence_current"]

def test_edit_revert_invalidates():
    wf=Workflow();reg=CandidateRegistry();selection=ManualSelection()
    wf.update("model","A")
    run=selection.stage(request(),{},reg,wf)
    wf.update("model","B");wf.update("model","A")
    assert selection.snapshot(wf)["model"]["status"]=="STALE"
    assert selection.take(request(),reg,wf) is None
    assert reg.snapshot(wf)[0]["validity_state"]=="STALE"
    assert not reg.snapshot(wf)[0]["validation_evidence_current"]

def test_replacement_cancels_previous_ready():
    wf=Workflow();reg=CandidateRegistry();selection=ManualSelection()
    a=selection.stage(request(),{},reg,wf)
    b=selection.stage(request(parameters={"alpha":2}),{},reg,wf)
    assert a["run_id"]!=b["run_id"]
    assert {r["status"] for r in reg.snapshot(wf)}=={"READY","CANCELLED"}

@pytest.mark.parametrize("mode",["test","nested"])
def test_no_independent_or_nested_selection(mode):
    with pytest.raises(ValueError):ManualSelection().stage(request(mode=mode),{},CandidateRegistry(),Workflow())
