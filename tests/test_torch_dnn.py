import numpy as np
import pytest
pytest.importorskip('torch')
from xtrust.science.model_catalog import build,configuration

def test_multiclass_and_repeatability():
    x=np.arange(90,dtype=float).reshape(30,3); y=np.array(['a','b','c']*10)
    p=configuration('classification','dnn',{'epochs':3})
    a=build('classification','dnn',p,42,30,3,3).fit(x,y)
    b=build('classification','dnn',p,42,30,3,3).fit(x,y)
    np.testing.assert_allclose(a.predict_proba(x),b.predict_proba(x))
    np.testing.assert_allclose(a.predict_proba(x).sum(axis=1),1,atol=1e-6)
    assert list(a.classes_)==['a','b','c']

def test_internal_validation():
    from sklearn.model_selection import train_test_split
    x=np.arange(120,dtype=float).reshape(40,3); y=np.sin(x[:,0])
    p=configuration('regression','dnn',{'epochs':4,'validation_fraction':.25,'patience':2,'scheduler':'plateau','batch_norm':'on','batch_size':7})
    a=build('regression','dnn',p,42,40,3,1).fit(x,y)
    train,_=train_test_split(np.arange(40),test_size=.25,random_state=42)
    np.testing.assert_allclose(a.mean_,x[train].mean(axis=0))
    assert len(a.validation_loss_curve_)==len(a.loss_curve_)==len(a.learning_rate_curve_)
    assert a.best_epoch_==np.argmin(a.validation_loss_curve_)+1
    assert np.isfinite(a.predict(x)).all()

def test_chronological_and_individual_widths():
    x=np.arange(120,dtype=float).reshape(40,3); y=np.sin(x[:,0])
    p=configuration('regression','dnn',{'epochs':2,'layers':2,'width_1':12,'width_2':7,'validation_fraction':.25})
    a=build('regression','dnn',p,42,40,3).fit(x,y,chronological=True)
    assert a.hidden_widths_==[12,7]
    assert a.internal_train_indices_.tolist()==list(range(30))
    assert a.internal_validation_indices_.tolist()==list(range(30,40))
    np.testing.assert_allclose(a.mean_,x[:30].mean(axis=0))

def test_inner_pipeline_isolation():
    from test_model_training import load
    from xtrust.science.model_training import run_experiment
    rows,p=load('regression')
    args=('regression','dnn','holdout',3,42,0,{'epochs':2,'validation_fraction':.2})
    f=run_experiment(rows,p,*args)['folds'][0]
    inner=f['internal_validation']
    assert inner['scope']=='inner_train_only_preprocessing'
    assert not set(inner['train_ids']) & set(inner['validation_ids'])
    mutated=[r.copy() for r in rows]
    for i in inner['validation_ids']: mutated[i-1][0]='99999'
    g=run_experiment(mutated,p,*args)['folds'][0]
    assert f['pipeline_fit_sha256']==g['pipeline_fit_sha256']

def test_arena_dnn():
    from test_model_training import load
    from xtrust.application.comparison import compare
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'dnn','params':{'epochs':2}}],['MAE'],'kfold',3,42,0)
    assert len(r['experiments'])==2

def test_walk_dnn():
    import datetime
    from xtrust.science.preprocessing import prepare
    from xtrust.science.model_training import run_experiment
    rows=[[(datetime.date(2024,1,1)+datetime.timedelta(days=i)).isoformat(),str(i),str(2*i+5)] for i in range(100)]
    p=prepare(rows,['time','x','y'],'c'*64,2,-1,'chronological',70,15,5,False,[],0)
    r=run_experiment(rows,p,'regression','dnn','walk',3,5,2,{'epochs':2,'validation_fraction':.2})
    for f in r['folds']:
        inner=f['internal_validation']
        assert max(inner['train_ids'])<min(inner['validation_ids'])
        assert max(inner['validation_ids'])+2<min(f['evaluation_ids'])


def test_group_dnn():
    from xtrust.science.preprocessing import prepare
    from xtrust.science.model_training import run_experiment
    rows=[[str(i),str(i%3),str(i//4),str(i*2+.2*(i%3))] for i in range(120)]
    p=prepare(rows,["x","z","group","y"],"b"*64,3,2,"random",70,15,5,False,[])
    r=run_experiment(rows,p,"regression","dnn","group",3,5,0,{"epochs":2,"validation_fraction":.2})
    for f in r["folds"]:
        inner=f["internal_validation"]
        groups=[{rows[i-1][2] for i in ids} for ids in (inner["train_ids"],inner["validation_ids"],f["evaluation_ids"])]
        assert not groups[0]&groups[1] and not groups[0]&groups[2] and not groups[1]&groups[2]
