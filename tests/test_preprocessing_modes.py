import copy
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.preprocessing_modes import mode_report,stage_mode_draft,digest
from xtrust.application.preprocessing import validate_plan

COLS=["x","category","row_id","mixed","y"]
def rows():
    return [[str(i+1) if i%7 else "", ["a","b","c"][i%3],str(i),str(i) if i%2 else "z",str(i%11+2)] for i in range(100)]

def prep(data,steps=()):
    return prepare(data,COLS,"synthetic",4,-1,"random",60,20,42,False,list(steps),-1,[2],identifier_column=2)

def test_mode_train_only_invariance_and_staging():
    data=rows();p=prep(data);report=mode_report(data,p)
    assert report["scope"]=="outer_train_only"
    assert {e["step"]["method"] for e in report["suggestions"] if e["automatic"]}=={"median","onehot"}
    altered=copy.deepcopy(data)
    for part in ["validation","test"]:
        for i,_ in p.partitions[part]:altered[i-1]=["999","new","unchanged","bad","999"]
    assert mode_report(altered,p)==report
    assert report["automatic_ids"]==["0:median","1:onehot"]
    assert not any(x["column"] in ("row_id","y") for x in report["diagnostics"])
    assert any(r["column"]=="mixed" and r["reason"]=="unsafe_or_sparse" for r in report["reviews"])
    staged=stage_mode_draft(p,report,"automatic",[])
    assert staged["receipt"]["draft_sha256"]==digest(staged["steps"])
    assert p.manifest["pipeline_spec"]==[]
    new=prep(data,staged["steps"])
    assert new.manifest["counts"]==p.manifest["counts"]
    assert not any(r["column_index"] in (0,1) for r in mode_report(data,new)["suggestions"])

def test_expert_no_automation_and_conflicts():
    p=prep(rows());report=mode_report(rows(),p)
    with pytest.raises(ValueError):stage_mode_draft(p,report,"expert",[])
    with pytest.raises(ValueError):stage_mode_draft(p,report,"automatic",["0:median"])
    with pytest.raises(ValueError):stage_mode_draft(p,report,"smart_guided",["4:median"])
    receipt=stage_mode_draft(p,report,"smart_guided",["1:onehot"])
    assert receipt["steps"]==[{"column":1,"method":"onehot"}]
    tampered=copy.deepcopy(report);tampered["automatic_ids"]=[]
    with pytest.raises(ValueError,match="identity"):stage_mode_draft(p,tampered,"automatic",[])
    p.manifest["seed"]=31
    with pytest.raises(ValueError,match="Stale"):stage_mode_draft(p,report,"smart_guided",["1:onehot"])

def test_temporal_no_automatic_imputation_and_protected_roles():
    from datetime import datetime,timedelta
    c=["t","x","y"];r=[[(datetime(2026,1,1)+timedelta(seconds=i)).isoformat(),str(i) if i not in (2,8,19) else "",str(i%5)] for i in range(90)]
    # Keep feature identities distinct even with blank cells.
    c.insert(2,"z");[row.insert(2,str(i+100)) for i,row in enumerate(r)]
    p=prepare(r,c,"abc",3,-1,"chronological",60,20,42,False,[],0)
    report=mode_report(r,p)
    assert any(i["reason"]=="temporal_missing" for i in report["reviews"])
    assert "1:median" not in report["automatic_ids"]
    assert not any(i["column"] in ("t","y") for i in report["diagnostics"])

def test_draft_mode_persistence_and_invalid_mode():
    draft=dict(schema="xtrust-pipeline-draft-v1",columns=COLS,target=4,group=-1,mode="random",train=60,validation=20,seed=42,dedup=False,steps=[],workflow_mode="smart_guided")
    assert validate_plan(draft,COLS)["workflow_mode"]=="smart_guided"
    draft["workflow_mode"]="bad"
    with pytest.raises(ValueError):validate_plan(draft,COLS)

def test_staged_pipeline_model_fit_and_cv_provenance():
    from xtrust.science.model_training import run_experiment
    data=rows()
    # Role filtering + manual exclusion of invalid mixed feature, then stage.
    p=prepare(data,COLS,"synthetic",4,-1,"random",60,20,42,False,[],-1,[2,3],identifier_column=2)
    report=mode_report(data,p)
    staged=stage_mode_draft(p,report,"automatic",[])
    q=prepare(data,COLS,"synthetic",4,-1,"random",60,20,42,False,staged["steps"],-1,[2,3],identifier_column=2)
    q.manifest["preprocessing_mode"]={"mode":"automatic","decision":staged["receipt"],"decisions":[staged["receipt"]]}
    for key in p.partitions:assert [i for i,_ in p.partitions[key]]==[i for i,_ in q.partitions[key]]
    result=run_experiment(data,q,"regression","ridge","kfold",3,42,0,{})
    assert result["preprocessing_mode"]["decision"]==staged["receipt"]
    assert any("conditional" in w for w in result["warnings"])
    assert len(result["folds"])==3
