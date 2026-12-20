import copy
import json
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.application.provenance import make_provenance
from xtrust.application.scientific_audit import (training_advice, audit_receipt, verify_receipt,
    export_receipt, attach_artifact, sha, runtime_identity)
from xtrust.application.workflow import Workflow
from xtrust.domain.locked_protocol import LockedProtocol

SOURCE="a"*64
ROLE="b"*64

def fixture():
    r=[[str(i) if i%7 else "", "SECRET_CATEGORY_"+str(i%2), str(i%2), str(i%2)] for i in range(100)]
    p=prepare(r,["x","category","copy","y"],SOURCE,3,-1,"stratified",60,20,42,False,[])
    p.manifest["role_identity"]=ROLE
    p.manifest["preprocessing_mode"]={"mode":"expert","decisions":[]}
    w=Workflow();w.update_roles(ROLE);w.start("prep");w.complete("prep")
    runs={"prep":attach_artifact(make_provenance("prep",SOURCE,{"seed":42}),p.manifest,"preprocessing_manifest")}
    return p,w,runs

def test_audit_integrity_no_raw_values_and_exclusive_export(tmp_path):
    p,w,r=fixture()
    receipt=audit_receipt(p,w,r)
    assert receipt["scope"]=="outer_train_only_advice" and receipt["split_id"]==LockedProtocol.from_prepared(p).split_id
    assert receipt["pipeline_approval_id"] is None and receipt["validation_approval_id"] is None
    assert receipt["ledger"][0]["artifact_sha256"]==sha(p.manifest)
    assert "SECRET_CATEGORY" not in json.dumps(receipt)
    assert "target_copy" in {a["code"] for a in receipt["advice"]}
    assert verify_receipt(receipt)==receipt["receipt_sha256"]
    path=tmp_path/"audit.json";export_receipt(receipt,path)
    assert json.loads(path.read_text(encoding='utf-8'))==receipt
    with pytest.raises(FileExistsError):export_receipt(receipt,path)
    corrupt=copy.deepcopy(receipt);corrupt["ledger"][0]["status"]="FAILED"
    with pytest.raises(ValueError,match="digest"):verify_receipt(corrupt)

def test_advice_does_not_read_holdouts():
    p,_,_=fixture();m=copy.deepcopy(p.manifest)
    m["class_counts"]["train"]={"0":100,"1":3}
    a=training_advice(m)
    assert {"class_imbalance","minority_neighbors"} <= {x["code"] for x in a}
    for key in ("class_counts","missing_feature_cells","nonfinite_feature_tokens"):
        m[key]["validation"]="not even valid"
        m[key]["test"]="not even valid"
    assert training_advice(m)==a

def test_stale_current_and_upstream_gate():
    p,w,r=fixture();w.start("science");w.complete("science")
    run=make_provenance("science",SOURCE,{"scope":"train_only"},r["prep"]["run_id"])
    r["science"]=attach_artifact(run,{"training_only":True},"science_dashboard")
    receipt=audit_receipt(p,w,r)
    assert next(v for v in receipt["ledger"] if v["channel"]=="science")["upstream_run_id"]==r["prep"]["run_id"]
    bad=copy.deepcopy(r);bad["science"]["upstream_run_id"]="wrong"
    with pytest.raises(ValueError,match="upstream"):audit_receipt(p,w,bad)
    w.update("science","changed")
    stale=next(v for v in audit_receipt(p,w,r)["ledger"] if v["channel"]=="science")
    assert stale=={"channel":"science","status":"STALE"}
    w.update("prep","changed")
    with pytest.raises(ValueError,match="Current"):audit_receipt(p,w,r)

def test_tampered_artifact_role_or_configuration_rejected():
    p,w,r=fixture();bad=copy.deepcopy(r);bad["prep"]["configuration"]["seed"]=43
    with pytest.raises(ValueError,match="provenance"):audit_receipt(p,w,bad)
    p.manifest["pipeline_spec"]=[{"column":0,"method":"median"}]
    with pytest.raises(ValueError,match="provenance"):audit_receipt(p,w,r)

def test_group_time_and_retrospective_warning():
    p,_,_=fixture();m=copy.deepcopy(p.manifest)
    m.update(split_mode="ordered",group_column="group",retrospective_future_values=True)
    m["preprocessing_mode"]["decisions"]=[{"id":"test"}]
    result={a["code"]:a for a in training_advice(m)}
    assert result["future_values"]["severity"]=="critical"
    assert {"group_protocol","temporal_protocol","conditional_cv"} <= result.keys()
    assert all(a["en"] and a["tr"] for a in result.values())

def test_runtime_and_hash_deterministic():
    a=runtime_identity();a["python"]="tampered"
    assert runtime_identity()["python"]!="tampered"
    assert sha({"b":1,"a":"ş"})==sha({"a":"ş","b":1})
    with pytest.raises(ValueError):sha({"bad":float("nan")})
