import csv
import json
import hashlib
from pathlib import Path
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared,transform,save_fitted,load_fitted,digest
from xtrust.science.validation import plan_validation,timestamp_values
from xtrust.application.preprocessing import transform_to_csv,export_validation,save_plan,load_plan

BASE=Path(__file__).resolve().parents[1]
def fixture():
    p=BASE/"SCIENTIFIC_PIPELINE_DEMO.csv"
    with p.open() as f:cols,*records=list(csv.reader(f))
    return cols,records,hashlib.sha256(p.read_bytes()).hexdigest()
def run(mode="chronological",steps=(),group=-1):
    c,r,h=fixture()
    return c,r,prepare(r,c,h,6,group,mode,70,15,42,False,steps,0 if mode=="chronological" else -1)

def test_verified_chronological_strict():
    c,r,d=run()
    assert d.manifest["timestamps_verified"]
    assert d.manifest["counts"]==dict(train=56,validation=12,test=12)
    for bad in (r[:2]+[r[1]]+r[3:], [r[1],r[0]]+r[2:]):
        with pytest.raises(ValueError,match="strictly increase"):prepare(bad,c,"0"*64,6,-1,"chronological",70,15,42,False,[],0)
    with pytest.raises(ValueError,match="ISO"):timestamp_values([["not a date"]],0)
    with pytest.raises(ValueError,match="Mixed"):timestamp_values([["2026-01-01T01:00Z"],["2026-01-02"]],0)

def test_fitted_replay_every_stateless_method(tmp_path):
    steps=[{"column":2,"method":"knn","predictor":3,"predictors":[3,4],"k":3},{"column":2,"method":"standard"},{"column":3,"method":"boxcox"},{"column":4,"method":"yeojohnson"},{"column":5,"method":"onehot"},{"column":0,"method":"drop"}]
    c,r,d=run(steps=steps)
    assert "donors" not in d.manifest["steps"][0]
    assert len(d.fit_assets[0]["scales"])==2
    envelope=from_prepared(d);path=tmp_path/"fit.json";save_fitted(d,path)
    assert load_fitted(path)==envelope
    for key,partition in d.partitions.items():
        out,values=transform(envelope,c,[r[i-1] for i,_ in partition])
        assert out==d.columns and values==[v for _,v in partition]
    with pytest.raises(FileExistsError):save_fitted(d,path)
    new=BASE/"SCIENTIFIC_PIPELINE_NEW_DATA.csv"
    with new.open() as f:cols,*rows=list(csv.reader(f))
    out,transformed=transform(envelope,cols,rows)
    assert "Class" not in out and transformed[0][out.index("Category__unknown")]=="1"
    result=transform_to_csv(path,cols,rows,tmp_path/"new.csv")
    assert result["refit"] is False and result["rows"]==6
    assert envelope==load_fitted(path)

@pytest.mark.parametrize("method",["mean","median","mode","minmax","robust","clip_iqr","clip_z","log1p","ordinal"])
def test_other_stateless_methods(method):
    col=5 if method in ("mode","ordinal") else 2
    c,r,d=run(steps=[{"column":col,"method":method}])
    out,vals=transform(from_prepared(d),c,[r[i-1] for i,_ in d.partitions["test"]])
    assert vals==[v for _,v in d.partitions["test"]]

def test_checksum_and_schema_rejection():
    c,r,d=run(steps=[{"column":2,"method":"standard"}])
    envelope=from_prepared(d);envelope["payload"]["steps"][0]["scale"]=0
    with pytest.raises(ValueError,match="checksum"):transform(envelope,c,r)
    envelope["sha256"]=digest(envelope["payload"])
    with pytest.raises(ValueError,match="scale"):transform(envelope,c,r)
    envelope=from_prepared(d)
    with pytest.raises(ValueError,match="schema"):transform(envelope,c[::-1],r)
    with pytest.raises(ValueError,match="stateless"):from_prepared(run(steps=[{"column":2,"method":"ffill"}])[2])

@pytest.mark.parametrize("mode",["kfold","stratified","walk"])
def test_fold_only_outer_training(mode,tmp_path):
    c,r,d=run()
    p=plan_validation(r,d,mode,4,42,0 if mode=="walk" else -1,1)
    ids={i for i,_ in d.partitions["train"]}
    assert p["outer_holdout_used"] is False and p["fit_status"]=="indices_only_refit_required"
    for fold in p["folds"]:
        tr=set(fold["train_ids"]);va=set(fold["validation_ids"])
        assert tr and va and not tr&va and tr|va<=ids
        if mode=="walk":assert max(tr)+1<min(va) and fold["train_end"]<fold["validation_start"]
        if mode=="stratified":assert set(fold["validation_class_counts"])=={"Low","High"}
    if mode!="walk":assert set().union(*(set(f["validation_ids"]) for f in p["folds"]))==ids
    assert p==plan_validation(r,d,mode,4,42,0 if mode=="walk" else -1,1)
    export_validation(p,tmp_path/"folds.json")
    with pytest.raises(FileExistsError):export_validation(p,tmp_path/"folds.json")

def test_group_fold_and_no_unverified_walk():
    c,r,h=fixture()
    r=[row[:5]+[str(i//4)]+row[6:] for i,row in enumerate(r)]
    d=prepare(r,c,h,6,5,"random",70,15,42,False,[])
    p=plan_validation(r,d,"group",4,42)
    for f in p["folds"]:
        assert not {r[i-1][5] for i in f["train_ids"]}&{r[i-1][5] for i in f["validation_ids"]}
    with pytest.raises(ValueError,match="verified chronological"):plan_validation(r,d,"walk",4,42,0)

def test_leakage_flag_training_only():
    c,r,h=fixture();r=[row[:-1]+[row[-1],row[-1]] for row in r];c=c[:-1]+["Proxy","Class"]
    d=prepare(r,c,h,7,-1,"chronological",70,15,42,False,[],0)
    assert {"column":"Proxy","kind":"exact_target_copy"} in d.manifest["leakage_flags"]

def test_chronological_multivariate_draft(tmp_path):
    c,r,h=fixture();p={"schema":"xtrust-pipeline-draft-v1","columns":c,"target":6,"group":-1,"mode":"chronological","timestamp":0,"train":70,"validation":15,"seed":42,"dedup":False,"steps":[{"column":2,"method":"knn","predictor":3,"predictors":[3,4],"k":5}]}
    path=tmp_path/"draft.json";save_plan(p,c,path);assert load_plan(c,path)==p
