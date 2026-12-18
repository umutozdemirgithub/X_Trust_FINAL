"""Real fit/predict coverage for every new family and bounded parameter schema."""
import csv,json,math
from pathlib import Path
from zipfile import ZipFile
import pytest
from xtrust.science.model_catalog import REG,CLS,BOOSTING,models,configuration,build
from xtrust.science.model_training import run_experiment
from xtrust.application.model_training import export_experiment
from test_model_training import load

NEW_REG=tuple(k for k in REG if k not in ("linear","ridge","lasso","elasticnet",*BOOSTING))
NEW_CLS=tuple(k for k in CLS if k not in ("logistic","knn","tree",*BOOSTING))

@pytest.mark.parametrize("name",NEW_REG)
def test_advanced_regression(name):
    rows,prep=load("regression")
    cfg={"C":100.0,"kernel":"linear"} if name=="svr" else {"quantile":.7,"alpha":.01} if name=="quantile" else {}
    r=run_experiment(rows,prep,"regression",name,"kfold",3,42,0,cfg)
    assert len(r["folds"])==3 and len(r["predictions"])==112
    assert math.isfinite(r["metrics"]["RMSE"])
    assert r["configured_parameters"]==configuration("regression",name,cfg)
    assert r["fit_ms"]>=0 and r["predict_ms"]>=0
    assert not r["outer_test_used"] and not r["outer_validation_used"]
    assert all(not set(f["train_ids"])&set(f["evaluation_ids"]) for f in r["folds"])
    if name in ("rf","extra","gboost","ada","tree_reg"):assert r["importance"]["available"] and r["charts"]["importance"]
    if name=="hist":assert not r["importance"]["available"]
    if name=="quantile":assert r["metrics"]["Pinball Loss"]>=0
    json.dumps(r,allow_nan=False)

@pytest.mark.parametrize("name",NEW_CLS)
def test_advanced_classification(name):
    rows,prep=load("classification")
    r=run_experiment(rows,prep,"classification",name,"stratified",3,42,0,{})
    assert len(r["folds"])==3 and r["metrics"]["Accuracy"]>.65
    assert r["charts"]["roc"] and r["charts"]["pr"]
    if name=="svm":
        assert r["metrics"]["Log Loss"] is None and r["metrics"]["Brier Score"] is None
        assert all("decision_score" in p and "probability" not in p for p in r["predictions"])
    else:
        assert all(0<=p["probability"]<=1 for p in r["predictions"])
        assert r["metrics"]["Log Loss"] is not None
    if name in ("rf","extra","gboost","ada"):assert r["charts"]["importance"]
    json.dumps(r,allow_nan=False)

@pytest.mark.parametrize("task,name,value",[
 ("regression","rf",{"n_estimators":201}),("regression","rf",{"n_estimators":1.5}),
 ("classification","svm",{"kernel":"invalid"}),("regression","quantile",{"quantile":1}),
 ("regression","huber",{"epsilon":1}),("classification","gnb",{"var_smoothing":float("nan")}),
 ("classification","rf",{"unknown":1}),("classification","rf",{"n_estimators":True})
])
def test_bad_params(task,name,value):
    with pytest.raises(ValueError):configuration(task,name,value)

def test_counts_and_parameter_defaults():
    assert len(REG)==18 and len(CLS)==15
    for task in ("regression","classification"):
        for spec in models(task):
            defaults=configuration(task,spec["key"],{})
            assert defaults=={p["key"]:p["default"] for p in spec["parameters"]}

def test_kernel_custom_and_budget():
    p=configuration("regression","svr",{"gamma_mode":"custom","gamma_value":.2,"epsilon":.25})
    model=build("regression","svr",p,42,100,5)
    assert model.gamma==.2 and model.epsilon==.25
    with pytest.raises(ValueError,match="budget"):build("regression","svr",p,42,7000,5)

def test_ensemble_budget():
    p=configuration("regression","rf",{"n_estimators":200})
    with pytest.raises(ValueError,match="budget"):build("regression","rf",p,42,20000,100)

def test_deterministic_forest():
    rows,prep=load("regression")
    args=(rows,prep,"regression","rf","kfold",3,42,0,{"n_estimators":10,"max_depth":4})
    a=run_experiment(*args);b=run_experiment(*args)
    assert a["predictions"]==b["predictions"] and a["metrics"]==b["metrics"]
    assert a["importance"]==b["importance"]

def test_svm_export(tmp_path):
    rows,prep=load("classification")
    r=run_experiment(rows,prep,"classification","svm","holdout",3,42,0,{"kernel":"linear"})
    p=tmp_path/"svm.zip";export_experiment(r,p)
    with ZipFile(p) as z:
        lines=list(csv.DictReader(z.read("predictions.csv").decode("utf-8-sig").splitlines()))
        assert all(row["decision_score"] and row["probability"]=="" for row in lines)
        data=json.loads(z.read("experiment_manifest.json"))
        assert data["configured_parameters"]["kernel"]=="linear"
        assert data["metrics"]["Log Loss"] is None
