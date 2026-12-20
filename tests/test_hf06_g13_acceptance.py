"""Gate contracts: source identity, log integrity, startup and fail-closed states."""
import hashlib
import importlib
import json
from pathlib import Path
import sys
import zipfile
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from hf06_acceptance import verify_candidate, review_evidence, stage_names, RELEASE
from hf06_startup_matrix import validate, SCALES
from xtrust.application.workflow import Workflow

def test_source_rejects_unmanifested_and_changed_code(tmp_path):
    src=tmp_path/"src";src.mkdir()
    (src/"a.py").write_text("a=1")
    manifest={"src/a.py":hashlib.sha256(b"a=1").hexdigest()}
    (tmp_path/"SOURCE_MANIFEST.json").write_text(json.dumps(manifest))
    assert verify_candidate(tmp_path)["files"]==1
    (src/"junk.py").write_text("a=2")
    with pytest.raises(ValueError,match="Unmanifested"):verify_candidate(tmp_path)
    (src/"junk.py").unlink()
    (src/"a.py").write_text("a=3")
    with pytest.raises(ValueError,match="hash mismatch"):verify_candidate(tmp_path)

def evidence(tmp_path, *, failed=False, bad_log=False, bad_status=False, unauthorized=False):
    manifest=tmp_path/"manifest.json";manifest.write_text("{}")
    records=[];logs={};blocked=False
    for i,name in enumerate(stage_names()):
        if blocked:
            records.append({"stage":name,"status":"NOT_RUN"});continue
        payload=(name+" test evidence").encode();code=int(failed and i==2)
        records.append(dict(stage=name,status="FAIL" if code else "PASS",exit_code=code,
                            log_sha256=hashlib.sha256(payload).hexdigest()))
        logs[name+".log"]=payload
        blocked=bool(code)
    if bad_status:records[-1]["status"]="PASS"
    if bad_log:logs[stage_names()[0]+".log"]=b"tampered"
    report=dict(schema="xtrust-hf06-k13-acceptance-v1",release=RELEASE,target="source",build_requested=False,
                source_manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                automated_status="FAIL" if failed else "PASS",
                physical_acceptance="PASS" if unauthorized else "PENDING_INDEPENDENT_REVIEW",stages=records)
    p=tmp_path/"evidence.zip"
    with zipfile.ZipFile(p,"w") as z:
        z.writestr("acceptance.json",json.dumps(report))
        for n,d in logs.items():z.writestr(n,d)
    return p,manifest

def test_pass_and_fail_evidence_review(tmp_path):
    a=tmp_path/"a";a.mkdir();p,m=evidence(a)
    assert review_evidence(p,m)["automated_status"]=="PASS"
    b=tmp_path/"b";b.mkdir();p,m=evidence(b,failed=True)
    assert review_evidence(p,m)["automated_status"]=="FAIL"

@pytest.mark.parametrize("kwargs",[{"bad_log":True},{"failed":True,"bad_status":True},{"unauthorized":True}])
def test_tampered_or_promoted_evidence_rejected(tmp_path,kwargs):
    p,m=evidence(tmp_path,**kwargs)
    with pytest.raises(ValueError):review_evidence(p,m)

def test_simulated_startup_contract():
    r=dict(release=RELEASE,title="Research Studio "+RELEASE,visible=True,workflow_ready=True,
           required_objects={k:True for k in ("preprocessingPane","modelPane","cnnTrainingPane","scientificAuditPanel")},
           workflow_status=Workflow().snapshot(),
           width=1440,height=900,minimum_width=760,minimum_height=650,device_pixel_ratio=1.25)
    assert len(SCALES)==5 and validate(r,1.25)
    assert not validate(r,1.5)
    assert r["workflow_status"].pop("analysis_preview") == "NOT_RUN"
    assert not validate(r,1.25)
    r["workflow_status"]["analysis_preview"] = "NOT_RUN"
    r["workflow_status"]["unexpected"] = "NOT_RUN"
    assert not validate(r,1.25)
    del r["workflow_status"]["unexpected"]
    assert validate(r,1.25)
    r["title"]="HF06-G11-CANDIDATE";assert not validate(r,1.25)
