"""Real external engine coverage; no mocks or replacement estimators."""
import json
import math
import pytest
from xtrust.science.model_catalog import BOOSTING,configuration,build
from xtrust.science.model_training import run_experiment
from xtrust.application.model_training import export_experiment
from test_model_training import load
from zipfile import ZipFile

@pytest.mark.parametrize("name",BOOSTING)
@pytest.mark.parametrize("task",["regression","classification"])
def test_boosting_experiment(name,task,tmp_path):
    rows,prep=load(task)
    mode="stratified" if task=="classification" else "kfold"
    r=run_experiment(rows,prep,task,name,mode,3,42,0,{"n_estimators":12})
    assert r["environment"]["boosting_library"]=={"xgb":"xgboost","lgbm":"lightgbm","cat":"catboost"}[name]
    assert r["environment"]["boosting_version"]
    assert len(r["folds"])==3 and not r["outer_test_used"]
    assert all(not set(f["train_ids"])&set(f["evaluation_ids"]) for f in r["folds"])
    assert all(f["training_loss"]["scope"]=="fold_train_only" for f in r["folds"])
    assert all(len(f["training_loss"]["values"])==12 for f in r["folds"])
    assert len(r["charts"]["training_loss"])==12 and all(math.isfinite(y) for x,y in r["charts"]["training_loss"])
    assert r["importance"]["available"] and r["charts"]["importance"]
    if task=="classification":
        assert r["metrics"]["Accuracy"]>.65
        assert all(p["predicted"] in r["labels"] and 0<=p["probability"]<=1 for p in r["predictions"])
        assert r["metrics"]["Log Loss"] is not None and r["metrics"]["Brier Score"] is not None
    else:
        assert math.isfinite(r["metrics"]["RMSE"])
    json.dumps(r,allow_nan=False)
    path=tmp_path/"result.zip";export_experiment(r,path)
    with ZipFile(path) as z:
        manifest=json.loads(z.read("experiment_manifest.json"))
        assert manifest["folds"][0]["training_loss"]["scope"]=="fold_train_only"
        assert json.loads(z.read("scientific_charts.json"))["training_loss"]==r["charts"]["training_loss"]

@pytest.mark.parametrize("name",BOOSTING)
def test_deterministic_boosting(name):
    rows,prep=load("classification")
    args=(rows,prep,"classification",name,"stratified",3,42,0,{"n_estimators":8})
    a=run_experiment(*args);b=run_experiment(*args)
    assert a["predictions"]==b["predictions"] and a["metrics"]==b["metrics"]
    assert a["charts"]["training_loss"]==b["charts"]["training_loss"]

@pytest.mark.parametrize("name",BOOSTING)
def test_boosting_budget(name):
    with pytest.raises(ValueError,match="budget"):
        build("regression",name,configuration("regression",name,{"n_estimators":200}),42,30000,100)

@pytest.mark.parametrize("name,params",[("xgb",{"subsample":0}),("cat",{"depth":9}),("lgbm",{"max_depth":2,"num_leaves":15}),("xgb",{"device":"cuda"}),("cat",{"allow_writing_files":True})])
def test_invalid_boosting_parameters(name,params):
    with pytest.raises(ValueError):configuration("classification",name,params)

@pytest.mark.parametrize("name",BOOSTING)
def test_holdout_target_does_not_influence_training_history(name):
    from copy import deepcopy
    rows,prepared=load("regression")
    altered=deepcopy(prepared)
    target=prepared.manifest["target_output_index"]
    altered.partitions["validation"]=[(i,[str(float(v)+9000) if j==target else v for j,v in enumerate(row)])
                                      for i,row in altered.partitions["validation"]]
    args=("regression",name,"holdout",3,42,0,{"n_estimators":8})
    a=run_experiment(rows,prepared,*args);b=run_experiment(rows,altered,*args)
    assert a["charts"]["training_loss"]==b["charts"]["training_loss"]
    assert [p["predicted"] for p in a["predictions"]]==[p["predicted"] for p in b["predictions"]]
    assert a["metrics"]["RMSE"]!=b["metrics"]["RMSE"]
