import json
import math
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.advanced_preprocessing import power
from xtrust.application.preprocessing import save_plan,load_plan

COLUMNS=["ID","X","Aux","Class"]
def run(rows,steps=(),mode="ordered",group=-1,columns=COLUMNS):
    return prepare(rows,columns,"fixture",len(columns)-1,group,mode,50,25,42,False,steps)
def rows(values):
    return [(str(i),str(x),str(i), "A" if i%2 else "B") for i,x in enumerate(values,1)]

@pytest.mark.parametrize("method",["boxcox","yeojohnson"])
def test_power_training_only(method):
    a=rows([1,2,5,9,11,16,20,50])
    b=a[:4]+rows([100,200,500,1000,2000,4000,8000,10000])[4:]
    fits=[run(r,[{"column":1,"method":method}]).manifest["steps"][0] for r in (a,b)]
    assert fits[0]["lambda_value"]==fits[1]["lambda_value"]
    for i,row in run(a,[{"column":1,"method":method}]).partitions["test"]:
        assert float(row[1])==pytest.approx(power(float(a[i-1][1]),fits[0]["lambda_value"],method))
        assert row[-1]==a[i-1][-1]

def test_boxcox_domain_and_yeojohnson_negative():
    with pytest.raises(ValueError,match="positive"):
        run(rows([1,2,3,4,-1,6,7,8]),[{"column":1,"method":"boxcox"}])
    r=run(rows([-4,-1,0,2,-5,6,7,8]),[{"column":1,"method":"yeojohnson"}])
    assert all(math.isfinite(float(row[1])) for part in r.partitions.values() for _,row in part)

def test_knn_train_only_and_fallback():
    r=rows([10,20,"",40,999,"","",800])
    r[6]=(r[6][0],"","",r[6][-1])
    step={"column":1,"method":"knn","predictor":2,"k":1}
    a=run(r,[step])
    assert a.partitions["train"][2][1][1]=="20" # tie: source 2 before 4
    assert a.partitions["validation"][1][1][1]=="40"
    assert a.partitions["test"][0][1][1]=="20"
    assert a.manifest["steps"][0]["donor_count"]==3
    assert a.manifest["steps"][0]["fallback_counts"]["test"]==1
    r[4]=(r[4][0],"-999999",r[4][2],r[4][3])
    assert run(r,[step]).partitions["validation"][1][1][1]=="40"
    for predictor in (1,3):
        with pytest.raises(ValueError,match="KNN"):run(r,[dict(step,predictor=predictor)])

@pytest.mark.parametrize("method,expected",[("ffill","2"),("bfill","8"),("interpolate","5")])
def test_temporal_partition_local(method,expected):
    r=run(rows([2,"",8,10,"",20,"",40]),[{"column":1,"method":method}])
    assert r.partitions["train"][1][1][1]==expected
    if method!="bfill":assert r.partitions["validation"][0][1][1]==""
    assert r.manifest["retrospective_future_values"]==(method!="ffill")
    assert r.manifest["steps"][0]["cross_partition"] is False
    with pytest.raises(ValueError,match="ordered"):run(rows(range(1,9)),[{"column":1,"method":method}],mode="random")

def test_stratified_class_presence_reproducible():
    rr=rows(range(1,31))
    a=run(rr,mode="stratified");b=run(rr,mode="stratified")
    assert a.partitions==b.partitions
    assert all(set(c)=={"A","B"} and min(c.values())>0 for c in a.manifest["class_counts"].values())
    assert a.manifest["cross_partition_raw_groups"]==0
    with pytest.raises(ValueError,match="three independent"):
        run(rows(range(1,5)),mode="stratified")

def test_stratified_group_mix_rejected():
    rr=[(str(i),str(i),"shared" if i<=2 else str(i),"A" if i%2 else "B") for i in range(1,15)]
    with pytest.raises(ValueError,match="mixed target"):
        run(rr,mode="stratified",group=2)

def test_draft_roundtrip_no_overwrite_schema(tmp_path):
    draft={"schema":"xtrust-pipeline-draft-v1","columns":COLUMNS,"target":3,"group":-1,"mode":"ordered","train":50,"validation":25,"seed":42,"dedup":False,"steps":[{"column":1,"method":"knn","predictor":2,"k":3}]}
    p=tmp_path/"plan.json";save_plan(draft,COLUMNS,p);assert load_plan(COLUMNS,p)==draft
    with pytest.raises(FileExistsError):save_plan(draft,COLUMNS,p)
    with pytest.raises(ValueError,match="schema"):load_plan(COLUMNS[::-1],p)
    p.write_text(json.dumps(dict(draft,steps=[{"column":3,"method":"mean"}])))
    with pytest.raises(ValueError):load_plan(COLUMNS,p)

def test_train_advisor_and_distribution():
    r=run(rows([1,"",3,4,50,60,70,80]),[{"column":1,"method":"median"}])
    m=r.manifest
    assert m["advisor_train_only"][0]["column"]=="X"
    assert m["before_missing_feature_cells"]["train"]==1
    assert m["missing_feature_cells"]["train"]==0
    d=next(a for a in m["train_distributions"] if a["column"]=="X")
    assert sum(c for _,c in d["before"]["hist"])==3 and sum(c for _,c in d["after"]["hist"])==4
