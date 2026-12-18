import csv
import math
from pathlib import Path
from zipfile import ZipFile
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.model_training import run_experiment,refit_fold
from xtrust.science.validation import plan_validation
from xtrust.application.model_training import export_experiment

BASE=Path(__file__).resolve().parents[1]
def load(task):
    with (BASE/("MODEL_REGRESSION_DEMO.csv" if task=="regression" else "MODEL_CLASSIFICATION_DEMO.csv")).open() as f:
        cols,*rows=list(csv.reader(f))
    result=prepare(rows,cols,"a"*64,3,-1,"random" if task=="regression" else "stratified",70,15,42,False,
                   ([{"column":0,"method":"median"}] if task=="regression" else [])+[{"column":i,"method":"standard"} for i in range(3)])
    return rows,result

@pytest.mark.parametrize("model",["linear","ridge","lasso","elasticnet"])
def test_regression(model):
    rows,prep=load("regression");r=run_experiment(rows,prep,"regression",model,"holdout",4,42,0,.01)
    assert r["metrics"]["R²"]>.8 and r["metrics"]["RMSE"]>=0
    assert r["outer_validation_used"] and not r["outer_test_used"]
    assert r["metrics"]["Adjusted R²"] is None
    assert len(r["predictions"])==24 and r["charts"]["actual"]

@pytest.mark.parametrize("model,param",[("logistic",1),("knn",5),("tree",5)])
def test_classification(model,param):
    rows,prep=load("classification");r=run_experiment(rows,prep,"classification",model,"stratified",4,42,0,param)
    assert len(r["folds"])==4 and r["metrics"]["Accuracy"]>.7
    assert sum(sum(a) for a in r["charts"]["confusion"])==len(r["predictions"])
    assert r["charts"]["roc"] and r["charts"]["pr"] and r["positive_label"]=="Normal"
    outer={i for i,_ in prep.partitions["train"]}
    assert {p["record"] for p in r["predictions"]}==outer
    for f in r["folds"]:assert not set(f["train_ids"])&set(f["evaluation_ids"])

def test_refit_independence():
    rows,prep=load("regression");plan=plan_validation(rows,prep,"kfold",4,42)
    fold=plan["folds"][0];a=refit_fold(rows,prep.manifest,fold)
    mutated=[r.copy() for r in rows]
    for i in set(range(1,len(rows)+1))-set(fold["train_ids"]):mutated[i-1][0]="99999"
    b=refit_fold(mutated,prep.manifest,fold)
    for x,y in zip(a.manifest["steps"],b.manifest["steps"]):
        for k in ("center","scale","fill"):
            if k in x:assert x[k]==y[k]
    r=run_experiment(rows,prep,"regression","linear","kfold",4,42,0,1)
    assert len({f["pipeline_fit_sha256"] for f in r["folds"]})==4
    assert not r["outer_validation_used"] and not r["outer_test_used"]

def test_group_and_walk():
    rows=[[str(i),str(i%3),str(i//4),str(i*2+.2*(i%3))] for i in range(120)]
    p=prepare(rows,["x","z","group","y"],"b"*64,3,2,"random",70,15,5,False,[])
    r=run_experiment(rows,p,"regression","linear","group",3,5,0,1)
    assert all("group" not in f["features"] for f in r["folds"])
    for f in r["folds"]:assert not {rows[i-1][2] for i in f["train_ids"]}&{rows[i-1][2] for i in f["evaluation_ids"]}
    import datetime
    rows=[[(datetime.date(2024,1,1)+datetime.timedelta(days=i)).isoformat(),str(i),str(2*i+5)] for i in range(100)]
    p=prepare(rows,["time","x","y"],"c"*64,2,-1,"chronological",70,15,5,False,[],0)
    r=run_experiment(rows,p,"regression","linear","walk",3,5,2,1)
    assert all(max(f["train_ids"])+2<min(f["evaluation_ids"]) for f in r["folds"])
    with pytest.raises(ValueError):run_experiment(rows,p,"regression","linear","kfold",3,5,0,1)

def test_test_and_export(tmp_path):
    rows,p=load("regression");r=run_experiment(rows,p,"regression","ridge","test",4,42,0,1)
    assert r["outer_test_used"] and not r["outer_validation_used"]
    z=tmp_path/"result.zip";export_experiment(r,z)
    with ZipFile(z) as f:assert set(f.namelist())=={"experiment_manifest.json","scientific_charts.json","predictions.csv"}
    with pytest.raises(FileExistsError):export_experiment(r,z)

def test_target_copy_block():
    rows=[[str(i),str(i),str(i%7)] for i in range(100)]
    p=prepare(rows,["y","copy","z"],"d"*64,0,-1,"random",70,15,42,False,[])
    with pytest.raises(ValueError,match="target-copy"):run_experiment(rows,p,"regression","linear","holdout",4,42,0,1)

def test_no_non_numeric_predictors():
    rows=[[str(i),str(i%2)+"a",str(i*2+1)] for i in range(100)]
    p=prepare(rows,["x","z","y"],"d"*64,2,-1,"random",70,15,42,False,[])
    with pytest.raises(ValueError,match="nonnumeric"):run_experiment(rows,p,"regression","linear","holdout",4,42,0,1)
