import numpy as np
import pytest
from xtrust.science.imbalance import (fit_imbalance_fold, imbalance_diagnostics, categorical_indices,
                                        validate_context, configuration)
from xtrust.science.model_training import run_experiment
from xtrust.science.preprocessing import prepare

def data():
    rng=np.random.default_rng(42)
    x=rng.normal(size=(90,3))
    y=np.array(["major"]*60+["minor"]*30)
    x[:,0]+=(y=="minor")*.4
    return x,y

@pytest.mark.parametrize("method",["random_over","random_under","smote","adasyn","class_weight","smotenc"])
def test_methods(method):
    x,y=data()
    cats=[]
    if method=="smotenc":
        x[:,2]=(x[:,2]>0).astype(float);cats=[2]
    cfg={"method":method,"k_neighbors":3}
    a=fit_imbalance_fold(x,y,list(range(len(y))),cfg,seed=9,categorical=cats)
    b=fit_imbalance_fold(x,y,list(range(len(y))),cfg,seed=9,categorical=cats)
    assert a.audit==b.audit
    np.testing.assert_array_equal(a.x,b.x)
    assert a.audit["before"]=={"major":60,"minor":30}
    assert not a.audit["evaluation_rows_resampled"]
    if method=="class_weight":
        assert np.sum(a.weights[y=="major"])==pytest.approx(45)
        assert np.sum(a.weights[y=="minor"])==pytest.approx(45)
    elif method=="adasyn":
        assert a.audit["after"]["minor"]>30
    else:
        assert len(set(a.audit["after"].values()))==1
    if cats: assert set(a.x[:,2])<={0.,1.}

@pytest.mark.parametrize("method",["smote","smotenc","adasyn"])
def test_small_minority(method):
    x,y=data()
    with pytest.raises(ValueError,match="Minority"):
        fit_imbalance_fold(x[:62],y[:62],list(range(62)),{"method":method},categorical=[2] if method=="smotenc" else [])

@pytest.mark.parametrize("mode",["group","stratified_group","walk","sliding"])
def test_invalid_protocol(mode):
    with pytest.raises(ValueError,match="blocked"):
        validate_context(configuration({"method":"random_over"}),"classification","tree",mode,{}, {})
    validate_context(configuration({"method":"class_weight"}),"classification","tree",mode,{}, {})

def test_categorical_guard():
    x,y=data();x[:,2]=(x[:,2]>0)
    with pytest.raises(ValueError):categorical_indices(["a","b","c"],{},x,"smote")
    m={"steps":[{"column":"c","method":"ordinal"}]}
    assert categorical_indices(["a","b","c"],m,x,"smotenc")==[2]
    with pytest.raises(ValueError):categorical_indices(["a","b","c"],m,x,"adasyn")

def test_metrics():
    r=imbalance_diagnostics(["a","a","b","b"],["a","a","a","b"],["a","b"])
    assert r["metrics"]["Balanced Accuracy"]==.75
    assert r["metrics"]["G-Mean"]==pytest.approx(np.sqrt(.5))
    assert r["per_class"][1]["recall"]==.5
    assert imbalance_diagnostics(["a"],["a"],["a","b"])["metrics"]["G-Mean"] is None

def prepared():
    x,y=data()
    rows=[[str(v) for v in row]+[label] for row,label in zip(x,y)]
    p=prepare(rows,["a","b","c","label"],"a"*64,3,-1,"stratified",70,15,42,False,[])
    return rows,p

@pytest.mark.parametrize("method",["random_over","random_under","smote","adasyn","class_weight"])
def test_fold_local_training(method):
    rows,p=prepared()
    cfg={"imbalance":{"method":method,"k_neighbors":3}}
    baseline=run_experiment(rows,p,"classification","tree","stratified",3,42,0,{})
    result=run_experiment(rows,p,"classification","tree","stratified",3,42,0,cfg)
    assert result["imbalance_configuration"]["method"]==method
    assert "G-Mean" in result["metrics"]
    assert result["charts"]["imbalance_before"]
    assert result["charts"]["class_recall"]
    for f,b in zip(result["folds"],baseline["folds"]):
        assert f["train_ids"]==b["train_ids"]
        assert f["evaluation_ids"]==b["evaluation_ids"]
        assert f["imbalance"]["original_train_count"]==len(f["train_ids"])
    assert [(v["record"],v["actual"]) for v in result["predictions"]]==[(v["record"],v["actual"]) for v in baseline["predictions"]]

def test_arena():
    from xtrust.application.comparison import compare
    rows,p=prepared()
    result=compare(rows,p,"classification",[{"name":"tree","params":{"imbalance":{"method":"random_over"}}},{"name":"logistic","params":{"imbalance":{"method":"class_weight"}}}],["G-Mean","MCC"],"stratified",3,42,0)
    assert len(result["rows"])==2
    assert all(r["values"]["G-Mean"] is not None for r in result["rows"])

@pytest.mark.parametrize("model",["logistic","tree","rf","extra","gnb","hist","gboost","ada","svm","mlp","xgb","lgbm","cat"])
def test_class_weight_models(model):
    rows,p=prepared()
    r=run_experiment(rows,p,"classification",model,"holdout",3,42,0,{"imbalance":{"method":"class_weight"}})
    assert r["folds"][0]["imbalance"]["class_weights"]

def test_double_weight_block():
    rows,p=prepared()
    with pytest.raises(ValueError,match="combine"):
        run_experiment(rows,p,"classification","tree","holdout",3,42,0,{"class_weight":"balanced","imbalance":{"method":"random_over"}})

def test_smotenc_pipeline():
    x,y=data()
    rows=[[str(a),str(b),"red" if c>0 else "blue",label] for (a,b,c),label in zip(x,y)]
    p=prepare(rows,["a","b","category","label"],"b"*64,3,-1,"stratified",70,15,42,False,[{"column":2,"method":"ordinal"}])
    result=run_experiment(rows,p,"classification","tree","stratified",3,42,0,{"imbalance":{"method":"smotenc","k_neighbors":3}})
    assert all(f["imbalance"]["categorical_indices"]==[2] for f in result["folds"])

def test_holdout_mutation_does_not_change_fit():
    x,y=data()
    rows,p=prepared()
    r=run_experiment(rows,p,"classification","tree","holdout",3,42,0,{"imbalance":{"method":"smote","k_neighbors":3}})
    changed=[row.copy() for row in rows]
    for i,_ in p.partitions["validation"]:changed[i-1][0]="1e7"
    q=prepare(changed,["a","b","c","label"],"a"*64,3,-1,"stratified",70,15,42,False,[])
    r2=run_experiment(changed,q,"classification","tree","holdout",3,42,0,{"imbalance":{"method":"smote","k_neighbors":3}})
    assert r["folds"][0]["imbalance"]==r2["folds"][0]["imbalance"]

def test_multiclass():
    rng=np.random.default_rng(5)
    rows=[[str(v) for v in row]+[label] for row,label in zip(rng.normal(size=(120,3)),["a"]*60+["b"]*40+["c"]*20)]
    p=prepare(rows,["a","b","c","label"],"a"*64,3,-1,"stratified",70,15,42,False,[])
    r=run_experiment(rows,p,"classification","tree","stratified",3,42,0,{"imbalance":{"method":"class_weight"}})
    assert len(r["class_diagnostics"]["per_class"])==3
    assert all(r["metrics"][k] is not None for k in ["Balanced Accuracy","MCC","G-Mean","F1 (macro)"])
