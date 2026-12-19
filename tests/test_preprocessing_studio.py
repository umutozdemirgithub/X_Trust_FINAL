import copy
import csv
from datetime import datetime,timedelta
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.application.preprocessing_studio import comparison,export_comparison
from xtrust.application.preprocessing import save_plan,load_plan

COLS=["x","cat","excluded","y"]
def records():
    return [[str(i) if i%9 else "", "a" if i%2 else "b",str(i),str(i%5+1)] for i in range(1,101)]
def fit(r,steps):
    return prepare(r,COLS,"demo",3,-1,"random",60,20,42,False,steps,-1,[2])

def test_aligned_lineage_changed_filter_and_export(tmp_path):
    r=records();before=copy.deepcopy(r)
    p=fit(r,[{"column":0,"method":"missing_indicator"},{"column":0,"method":"median"},{"column":1,"method":"onehot"}])
    lineage=p.manifest["source_output_lineage"]
    assert lineage[0]["primary_outputs"]==["x"] and lineage[0]["derived_outputs"]==["x__missing_indicator"]
    assert lineage[1]["primary_outputs"]==["cat__cat_1","cat__cat_2","cat__missing","cat__unknown"]
    assert lineage[2]["primary_outputs"]==[] and lineage[2]["role"]=="excluded"
    a=comparison(r,p,0,"x")
    assert a["scope"]=="outer_train_only" and a["total"]==len(p.partitions["train"])
    assert a["counts"]["changed"]==a["before_missing"]>0 and a["after_missing"]==0
    assert a["numeric_pairs"]==a["total"]-a["before_missing"]
    assert a["histogram"]["paired"]==a["numeric_pairs"]
    assert sum(a["histogram"]["before"])==sum(a["histogram"]["after"])==a["numeric_pairs"]
    assert a["rows"][0][0]==p.partitions["train"][0][0]
    changed=comparison(r,p,0,"x","changed",0,2);assert changed["filtered"]==a["counts"]["changed"]
    assert len(changed["rows"])==2 and all(row[3]=="changed" for row in changed["rows"])
    second=comparison(r,p,0,"x","changed",1,2);assert not set(x[0] for x in changed["rows"])&set(x[0] for x in second["rows"])
    assert r==before
    path=tmp_path/"pairs.csv";assert export_comparison(r,p,0,"x",path)==a["total"]
    with path.open(encoding="utf-8-sig",newline="") as f:out=list(csv.DictReader(f))
    assert [int(x["source_record"]) for x in out]==[i for i,_ in p.partitions["train"]]
    assert out[0]["before"]==r[int(out[0]["source_record"])-1][0]
    with pytest.raises(FileExistsError):export_comparison(r,p,0,"x",path)

def test_holdout_invariance_and_derived_semantics():
    r=records();p=fit(r,[{"column":1,"method":"onehot"}]);a=comparison(r,p,1,"cat__cat_1")
    assert not a["scalar_pair"] and not a["scatter"] and a["counts"]["derived"]==a["total"]
    mutated=copy.deepcopy(r)
    for part in ("validation","test"):
        for i,_ in p.partitions[part]:mutated[i-1][1]="other"
    assert comparison(mutated,p,1,"cat__cat_1")==a
    removed=comparison(r,p,2,"")
    assert removed["counts"]["removed"]==removed["total"] and removed["after_missing"] is None
    assert all(row[2] is None for row in removed["rows"])
    with pytest.raises(ValueError):comparison(r,p,1,"x")
    with pytest.raises(ValueError):comparison(r,p,3,"y")
    with pytest.raises(ValueError):comparison(r,p,0,"x","all",-1)

def test_temporal_lineage_and_column_shift():
    c=["time","a","x","y"];r=[[(datetime(2026,1,1)+timedelta(seconds=i)).isoformat(),str(i+100),str(i+1),str(i%5)] for i in range(100)]
    p=prepare(r,c,"demo",3,-1,"chronological",60,20,42,False,[{"column":2,"method":"ts_lag","window":2},{"column":1,"method":"drop"}],0)
    l=p.manifest["source_output_lineage"];assert l[1]["primary_outputs"]==[]
    assert l[2]["derived_outputs"]==["x__lag_2","x__lag_2_available"]
    a=comparison(r,p,2,"x__lag_2_available")
    assert not a["scalar_pair"] and a["counts"]["derived"]==60
    assert a["rows"][0][2]=="0"

def test_draft_advanced_parameter_roundtrip(tmp_path):
    c=["a","b","c","d","e","f","g","h","y"]
    p=dict(schema="xtrust-pipeline-draft-v1",columns=c,target=8,group=-1,mode="random",train=60,validation=20,seed=42,dedup=False,workflow_mode="expert",steps=[
        {"column":0,"method":"constant","value":"7"},{"column":1,"method":"advanced_minmax","feature_range":[-2,3]},
        {"column":2,"method":"winsorize","lower_quantile":.05,"upper_quantile":.95},
        {"column":3,"method":"robust_iqr","quantile_range":[.2,.8]},{"column":4,"method":"advanced_yeojohnson","lambda_value":.7},
        {"column":5,"method":"iterative","predictors":[0,1]},{"column":6,"method":"ordinal","unknown_policy":"reject","order":["A","B"]},
        {"column":7,"method":"frequency","min_count":3,"unknown_policy":"fallback"}])
    path=tmp_path/"draft.json";save_plan(p,c,path);assert load_plan(c,path)==p
    bad=copy.deepcopy(p);bad["steps"][1]["feature_range"]=[3,-2]
    with pytest.raises(ValueError):save_plan(bad,c,tmp_path/"bad.json")
    bad=copy.deepcopy(p);bad["steps"].append({"column":6,"method":"median"})
    with pytest.raises(ValueError,match="terminal"):save_plan(bad,c,tmp_path/"bad2.json")
