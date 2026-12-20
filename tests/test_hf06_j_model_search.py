"""Real bounded searches; locked membership, reproducibility and registry."""
from copy import deepcopy
from types import SimpleNamespace
import math
import pytest

from test_model_training import load
from xtrust.application.preprocessing import plan_validation
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.model_search import (prepare_search, run_search, preset, _pool,
                                              SearchCancelled, export_search)
from xtrust.application.candidate_registry import CandidateRegistry, digest
from xtrust.application.provenance import make_provenance
from xtrust.application.scientific_audit import attach_artifact
from xtrust.application.workflow import Workflow

def fixture(task="regression",mode=None):
    rows,p=load(task)
    roles=SimpleNamespace(identity="test-roles",dataset_id=p.manifest["source_sha256"])
    p.manifest["role_identity"]=roles.identity
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,mode or ("kfold" if task=="regression" else "stratified"),3,42))
    reg=PipelineRegistry();reg.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest["pipeline_spec"]);reg.approve(p,roles)
    return rows,p,roles,reg,lock

def config(f,task="regression",origin="HPO",strategy="grid",names=("ridge",),budget=4,seed=7,prune=False,patience=0,spaces=None,objective=None):
    _,p,roles,reg,lock=f
    return prepare_search(p,roles,reg,lock,task,origin,strategy,objective or ("RMSE" if task=="regression" else "F1 (macro)"),
                          spaces or preset(task,list(names)),budget,seed,prune,patience)

@pytest.mark.parametrize("strategy",["grid","random","bayesian"])
def test_real_search_reproducible(strategy):
    f=fixture();c=config(f,strategy=strategy)
    a=run_search(*f,c);b=run_search(*f,c)
    assert a["counts"]=={"COMPLETE":4}
    assert a["ranking"]==b["ranking"]
    assert [(t["parameters"],t["score"]) for t in a["trials"]]==[(t["parameters"],t["score"]) for t in b["trials"]]
    assert len({digest(t["parameters"]) for t in a["trials"]})==4
    assert all(t["membership_sha256"]==c["membership_sha256"] and len(t["fold_scores"])==3 for t in a["trials"])
    assert not a["outer_test_used"] and not a["outer_validation_used"]
    if strategy=="bayesian":assert a["trials"][-1]["proposal"]=="bayesian_expected_improvement"

def test_automl_balanced_and_classification():
    f=fixture("classification");c=config(f,task="classification",origin="AUTOML",names=("logistic","tree"),budget=4)
    r=run_search(*f,c)
    assert [t["model"] for t in r["trials"]]==["logistic","tree","logistic","tree"]
    assert r["counts"]=={"COMPLETE":4}
    assert r["best_trial"]==max(r["trials"],key=lambda t:t["score"])["trial_id"]
    assert all("MCC" in t["metrics"] for t in r["trials"])

@pytest.mark.parametrize("changes",[
    {"budget":25},{"budget":0},{"seed":-1},{"origin":"AUTOML"},{"objective":"fit_ms"},
    {"strategy":"unsupported"},{"patience":11},
    {"spaces":{"ridge":{"space":{"alpha":[1,1.0]},"fixed":{}}}},
    {"spaces":{"ridge":{"space":{"alpha":[-1]},"fixed":{}}}},
    {"spaces":{"cnn":{"space":{},"fixed":{}}}},
    {"spaces":{"ridge":{"space":{"alpha":[1,2]},"fixed":{"alpha":3}}}},
    {"spaces":{"lgbm":{"space":{"num_leaves":[255]},"fixed":{"max_depth":2}}}},
])
def test_invalid_request(changes):
    f=fixture()
    with pytest.raises(ValueError):config(f,**changes)

def test_no_outer_scoring(monkeypatch):
    f=fixture();c=config(f,budget=2)
    rows,p,*_=f
    a=run_search(*f,c)
    # Change raw holdout target and predictors to unique finite values. Approved
    # fitted snapshot and memberships stay unchanged; structural audit still runs.
    changed=deepcopy(rows)
    for part in ("validation","test"):
        for i,_ in p.partitions[part]:changed[i-1]=[str(100000+i*10+j) for j in range(len(rows[0]))]
    b=run_search(changed,*f[1:],c)
    assert [t["score"] for t in a["trials"]]==[t["score"] for t in b["trials"]]

def test_cancel_and_tampered_context():
    f=fixture();c=config(f)
    with pytest.raises(SearchCancelled):run_search(*f,c,cancelled=lambda:True)
    bad=deepcopy(c);bad["mode"]="test"
    with pytest.raises(ValueError):run_search(*f,bad)
    bad=deepcopy(c);bad["pipeline_id"]="wrong"
    with pytest.raises(ValueError):run_search(*f,bad)

def test_registry_and_stale_export(tmp_path):
    f=fixture();c=config(f,budget=2);r=run_search(*f,c)
    wf=Workflow();wf.start("search")
    receipt=attach_artifact(make_provenance("search",f[1].manifest["source_sha256"],c),r,"search_report")
    reg=CandidateRegistry();ids=reg.record_search(receipt,r,wf);wf.complete("search")
    assert len(ids)==2 and all(t["origin"]=="HPO" and t["validation_evidence_current"] and t["arena_role"]=="UNRANKED" for t in reg.snapshot(wf))
    wf.update("prep","changed")
    assert all(t["status"]=="STALE" for t in reg.snapshot(wf))
    path=tmp_path/"report.json";export_search(r,path)
    with pytest.raises(FileExistsError):export_search(r,path)

def test_registry_rejects_tampered_ranking_atomically():
    f=fixture();c=config(f,budget=2);r=run_search(*f,c);r["ranking"].reverse()
    wf=Workflow();wf.start("search");reg=CandidateRegistry()
    receipt=attach_artifact(make_provenance("search",f[1].manifest["source_sha256"],c),r,"search_report")
    with pytest.raises(ValueError):reg.record_search(receipt,r,wf)
    assert reg.snapshot(wf)==[]

def test_pruned_never_ranks(monkeypatch):
    import xtrust.application.model_search as m
    f=fixture();c=config(f,prune=True)
    original=m.run_experiment
    # Deterministic objective values demonstrate the pruning decision; true
    # completed trials still use actual fit/membership and scientific reports.
    count=0
    def wrapped(*args,fold_observer=None,**kwargs):
        nonlocal count
        count+=1;scale=1000 if count>2 else 1
        def observed(summary):
            altered=dict(summary,metrics=dict(summary["metrics"]))
            altered["metrics"]["RMSE"]*=scale;fold_observer(altered)
        return original(*args,fold_observer=observed,**kwargs)
    monkeypatch.setattr(m,"run_experiment",wrapped)
    r=run_search(*f,c)
    assert r["counts"]=={"COMPLETE":2,"PRUNED":2}
    assert r["ranking"]==[1,2] and all(t["score"] is None for t in r["trials"] if t["status"]=="PRUNED")

def test_failure_stays_unranked():
    f=fixture("classification")
    c=config(f,task="classification",names=("knn",),spaces={"knn":{"space":{"n_neighbors":[3,5]},"fixed":{"imbalance":{"method":"class_weight"}}}})
    r=run_search(*f,c)
    assert r["status"]=="NO_VALID_TRIAL" and r["ranking"]==[] and all(not t["preflight_passed"] for t in r["trials"])
    wf=Workflow();wf.start("search");reg=CandidateRegistry()
    receipt=attach_artifact(make_provenance("search",f[1].manifest["source_sha256"],c),r,"search_report")
    reg.record_search(receipt,r,wf);wf.fail("search")
    assert all([e["state"] for e in t["lifecycle_events"]]==["DRAFT","FAILED"] for t in reg.snapshot(wf))

@pytest.mark.parametrize("mode",["group","walk"])
def test_group_and_chronological_search(mode):
    from xtrust.science.preprocessing import prepare
    from datetime import date,timedelta
    if mode=="group":
        rows=[[str(i),str(i%3),str(i//4),str(i*2+.2*(i%3))] for i in range(120)]
        p=prepare(rows,["x","z","group","y"],"b"*64,3,2,"random",70,15,5,False,[])
        ti,gap=-1,0
    else:
        rows=[[(date(2024,1,1)+timedelta(days=i)).isoformat(),str(i),str(2*i+5)] for i in range(100)]
        p=prepare(rows,["time","x","y"],"c"*64,2,-1,"chronological",70,15,5,False,[],0)
        ti,gap=0,2
    roles=SimpleNamespace(identity="roles",dataset_id=p.manifest["source_sha256"]);p.manifest["role_identity"]=roles.identity
    plan=plan_validation(rows,p,mode,3,5,ti,gap)
    lock=LockedProtocol.from_prepared(p).with_validation(plan)
    reg=PipelineRegistry();reg.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest["pipeline_spec"]);reg.approve(p,roles)
    f=(rows,p,roles,reg,lock);c=config(f,budget=2)
    r=run_search(*f,c)
    assert r["counts"]=={"COMPLETE":2} and r["configuration"]["mode"]==mode
    assert all(t["membership_sha256"]==c["membership_sha256"] for t in r["trials"])

def test_search_rejects_nested():
    f=fixture(mode="nested")
    with pytest.raises(ValueError,match="non-nested"):config(f)

def test_search_patience():
    f=fixture();c=config(f,budget=4,patience=1)
    r=run_search(*f,c)
    assert r["stop_reason"]=="search_patience" and len(r["trials"])<4
