import copy
import json

import pytest

from xtrust.application.candidate_registry import CandidateRegistry, definitions, digest
from xtrust.application.provenance import make_provenance
from xtrust.application.workflow import Workflow

SOURCE="a"*64

def request(channel="model", **changes):
    c=dict(task="regression", role_identity="roles", validation_id="cv", split_id="split",
           pipeline_id="pipeline", feature_approval_id=None, feature_draft=None,
           mode="kfold", k=3, seed=42, gap=0, model="ridge", parameters={})
    c.update(changes)
    return make_provenance(channel,SOURCE,c)

def start(reg, wf, r):
    entries=reg.prepare(r)
    r["candidate_ids"]=reg.register_draft(r,wf)
    reg.ready(r,wf);reg.queue(r,wf)
    wf.start(r["channel"]);reg.start(r,wf)
    return entries

def experiment(r, name="ridge", id="exp"):
    c=r["configuration"]
    return dict(id=id,model=name,task=c["task"],source_sha256=r["source_sha256"],
                mode=c["mode"],seed=c["seed"],split_id=c["split_id"],validation_id=c["validation_id"])

def finish(reg,wf,r,artifact):
    r["artifact_sha256"]=digest(artifact)
    reg.finish(r,artifact)
    wf.complete(r["channel"])

def test_normalized_candidate_identity_shared_across_single_and_comparison():
    a=definitions(request())[0]
    b=definitions(request("comparison",models=[{"name":"ridge","params":{"alpha":1.0}}],metrics=["MAE"]))[0]
    assert a==b
    assert a["candidate_id"]==digest({k:v for k,v in a.items() if k!="candidate_id"})

@pytest.mark.parametrize("change",[
    {"seed":43},{"pipeline_id":"new"},{"split_id":"new"},{"validation_id":"new"},
    {"role_identity":"new"},{"feature_approval_id":"new","feature_draft":"[]"},
    {"mode":"holdout"},{"parameters":{"alpha":2.0}}
])
def test_identity_changes_for_scientific_configuration(change):
    assert definitions(request())[0]["candidate_id"]!=definitions(request(**change))[0]["candidate_id"]

def test_lifecycle_retries_and_context_invalidation():
    r=request();reg=CandidateRegistry();wf=Workflow()
    start(reg,wf,r)
    assert reg.snapshot(wf)[0]["status"]=="RUNNING"
    finish(reg,wf,r,experiment(r))
    x=reg.snapshot(wf)[0]
    assert x["validation_evidence_current"] and x["artifact_sha256"]==r["artifact_sha256"]
    wf.update_roles("different")
    assert reg.snapshot(wf)[0]["status"]=="STALE"
    r2=request();start(reg,wf,r2);reg.fail(r2["run_id"],True);wf.fail("model",True)
    rows=reg.snapshot(wf)
    assert {a["status"] for a in rows}=={"STALE","CANCELLED"}
    assert len({a["candidate_id"] for a in rows})==1 and len({a["run_id"] for a in rows})==2

def test_batch_atomic_and_failure():
    reg=CandidateRegistry();wf=Workflow()
    r=request("comparison",models=[{"name":"ridge"},{"name":"linear"}])
    start(reg,wf,r)
    artifact=dict(kind="comparison",experiments=[experiment(r)])
    r["artifact_sha256"]=digest(artifact)
    with pytest.raises(ValueError,match="inventory"):reg.finish(r,artifact)
    assert all(a["status"]=="RUNNING" and not a["artifact_sha256"] for a in reg.snapshot(wf))
    reg.fail(r["run_id"]);wf.fail("comparison")
    assert all(a["status"]=="FAILED" for a in reg.snapshot(wf))

def test_duplicate_and_tampering_rejected():
    reg=CandidateRegistry();wf=Workflow();r=request()
    start(reg,wf,r)
    with pytest.raises(ValueError,match="Duplicate"):reg.prepare(r)
    art=experiment(r);r["artifact_sha256"]=digest(art)
    art["mode"]="test"
    with pytest.raises(ValueError,match="artifact"):reg.finish(r,art)
    r["artifact_sha256"]=digest(art)
    with pytest.raises(ValueError,match="identity"):reg.finish(r,art)
    with pytest.raises(RuntimeError,match="active"):reg.reset()

def test_stale_during_execution_and_reset():
    reg=CandidateRegistry();wf=Workflow();r=request()
    start(reg,wf,r);wf.update("model","new")
    finish(reg,wf,r,experiment(r))
    assert reg.snapshot(wf)[0]["status"]=="STALE"
    reg.reset();assert reg.snapshot(wf)==[]

def test_test_evaluation_not_selection_and_export(tmp_path):
    reg=CandidateRegistry();wf=Workflow();r=request(mode="test")
    start(reg,wf,r);finish(reg,wf,r,experiment(r))
    rows=reg.snapshot(wf);assert rows[0]["status"]=="CURRENT" and not rows[0]["validation_evidence_current"]
    rows[0]["parameters"]["estimator"]["alpha"]=999
    p=tmp_path/"registry.json";reg.export(wf,p)
    export=json.loads(p.read_text())
    assert export["candidates"][0]["parameters"]["estimator"]["alpha"]==1.0
    assert export["candidates"][0]["evaluation_scope"]=="independent_test"
    with pytest.raises(FileExistsError):reg.export(wf,p)
    with pytest.raises(ValueError,match="Independent"):definitions(request("comparison",mode="test",models=[{"name":"ridge"}]))

def test_sequence_arena_inventory_and_scope():
    r=make_provenance("cnn",SOURCE,dict(task="regression",target=3,features=[1,2],timestamp=0,group=-1,
                                       role_identity="r",parameters={"epochs":2},seed=42,arena=True,train_pct=60,validation_pct=20))
    reg=CandidateRegistry();wf=Workflow();ds=start(reg,wf,r)
    assert [d["model"] for d in ds]==["cnn","dnn","linear","random_forest"]
    assert all(d["evaluation_scope"]=="independent_test" for d in ds)
    artifact=dict(manifest=dict(task="regression",seed=42,models=[d["model"] for d in ds]),
                  folds=[dict(metrics={d["model"]:{} for d in ds})])
    finish(reg,wf,r,artifact)
    assert all(a["status"]=="CURRENT" and not a["validation_evidence_current"] for a in reg.snapshot(wf))

def test_multi_target_exploratory_and_configuration_integrity():
    c=dict(task="multioutput_regression",model="ridge",role_identity="r",features=["x"],
           targets=["y","z"],seed=42,protected=[])
    r=make_provenance("multi",SOURCE,c)
    reg=CandidateRegistry();wf=Workflow()
    bad=copy.deepcopy(r);bad["configuration"]["seed"]=9
    with pytest.raises(ValueError,match="configuration"):reg.prepare(bad)
    start(reg,wf,r)
    finish(reg,wf,r,dict(**c,validation_mode="random_holdout_75_25"))
    row=reg.snapshot(wf)[0];assert row["evaluation_scope"]=="exploratory" and not row["validation_evidence_current"]

def test_nested_evaluation_not_selection():
    assert definitions(request(mode="nested"))[0]["evaluation_scope"]=="nested_outer_evaluation"


def test_positional_csv_multi_target_adapter():
    from xtrust.application.multioutput import run_csv_multi_holdout
    rows=[(str(i),str(i*2),str(i*3),str(i+1000)) for i in range(40)]
    r=run_csv_multi_holdout(rows,["x","y","z","id"],["x"],["z","y"],
                            "multioutput_regression",name="linear",protected_columns=["id"])
    assert r["targets"]==["z","y"] and r["per_target"][0]["MAE"]<1e-8
    with pytest.raises(ValueError,match="Identifier"):
        run_csv_multi_holdout(rows,["x","y","z","id"],["id"],["y","z"],
                              "multioutput_regression",protected_columns=["id"])


def test_explicit_draft_ready_queue_and_stale_gate():
    reg=CandidateRegistry();wf=Workflow();r=request()
    r["candidate_ids"]=reg.register_draft(r,wf)
    assert reg.snapshot(wf)[0]["execution_state"]=="DRAFT"
    with pytest.raises(ValueError,match="transition"):reg.queue(r,wf)
    reg.ready(r,wf)
    assert reg.snapshot(wf)[0]["execution_state"]=="READY"
    reg.queue(r,wf)
    assert reg.snapshot(wf)[0]["execution_state"]=="QUEUED"
    wf.update("model","changed")
    wf.start("model")
    with pytest.raises(ValueError,match="revision"):reg.start(r,wf)
    reg.fail(r["run_id"],True);wf.fail("model",True)
    assert [e["state"] for e in reg.snapshot(wf)[0]["lifecycle_events"]]==["DRAFT","READY","QUEUED","CANCELLED"]

@pytest.mark.parametrize("origin",["HPO","AUTOML"])
def test_future_search_origin_contract_and_test_isolation(origin):
    r=request();r.update(origin=origin,origin_reference="search-001/trial-007")
    assert definitions(r)[0]["origin"]==origin
    independent=request(mode="test");independent.update(origin=origin,origin_reference="trial")
    with pytest.raises(ValueError,match="Search origins"):definitions(independent)
    r.pop("origin_reference")
    with pytest.raises(ValueError,match="reference"):definitions(r)

def test_arena_role_orthogonal_and_preserved_after_stale():
    r=request("comparison",models=[{"name":"ridge"},{"name":"linear"}])
    reg=CandidateRegistry();wf=Workflow();ds=start(reg,wf,r)
    roles={ds[0]["candidate_id"]:"CHAMPION",ds[1]["candidate_id"]:"CHALLENGER"}
    with pytest.raises(ValueError,match="current"):reg.assign_arena_roles(wf,r["run_id"],roles,"decision-1")
    finish(reg,wf,r,dict(kind="comparison",experiments=[experiment(r,"ridge","a"),experiment(r,"linear","b")]))
    reg.assign_arena_roles(wf,r["run_id"],roles,"decision-1")
    rows=reg.snapshot(wf)
    assert {a["arena_role"] for a in rows}=={"CHAMPION","CHALLENGER"}
    assert all(a["execution_state"]=="EVALUATED" and a["validity_state"]=="CURRENT" for a in rows)
    assert all([e["state"] for e in a["lifecycle_events"]]==["DRAFT","READY","QUEUED","TRAINING","TRAINED","EVALUATED"] for a in rows)
    wf.update("comparison","changed")
    assert all(a["validity_state"]=="STALE" and a["execution_state"]=="EVALUATED" for a in reg.snapshot(wf))
    assert {a["arena_role"] for a in reg.snapshot(wf)}=={"CHAMPION","CHALLENGER"}
    with pytest.raises(ValueError,match="current"):reg.assign_arena_roles(wf,r["run_id"],roles,"decision-2")

def test_dataset_reload_preserves_stale_candidate_history():
    reg=CandidateRegistry();wf=Workflow();r=request()
    start(reg,wf,r);finish(reg,wf,r,experiment(r))
    wf.reset()
    assert len(reg.snapshot(wf))==1 and reg.snapshot(wf)[0]["validity_state"]=="STALE"
    c=r["configuration"]
    new=make_provenance("model","b"*64,c)
    start(reg,wf,new);finish(reg,wf,new,experiment(new))
    rows=reg.snapshot(wf)
    assert [r["validity_state"] for r in rows]==["CURRENT","STALE"]
    assert len({r["source_sha256"] for r in rows})==2
