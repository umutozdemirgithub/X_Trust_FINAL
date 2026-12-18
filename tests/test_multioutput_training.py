import numpy as np
import pytest
from xtrust.science.multioutput_training import fit_fold

@pytest.fixture
def data():
    x=np.random.default_rng(42).normal(size=(60,3)); y=np.column_stack([x[:,0]>0,x[:,1]>0]).astype(int)
    return x,y

def test_multilabel(data):
    x,y=data; r=fit_fold(x,y,list(range(40)),list(range(40,60)),['a','b'],'multilabel')
    assert np.asarray(r['probabilities']).shape==(20,2)
    assert r['metrics']['Subset Accuracy']>.7

def test_regression(data):
    x,_=data; y=x[:,:2]*2; r=fit_fold(x,y,list(range(40)),list(range(40,60)),['a','b'],'multioutput_regression')
    assert all(t['RMSE']<.2 for t in r['per_target'])

def test_overlap(data):
    x,y=data
    with pytest.raises(ValueError):fit_fold(x,y,[0,1,2],[2,3],['a','b'],'multilabel')

def test_holdout_invariance(data):
    x,y=data; tr=list(range(40)); va=list(range(40,60)); a=fit_fold(x,y,tr,va,['a','b'],'multilabel'); y[40:]=1-y[40:]; b=fit_fold(x,y,tr,va,['a','b'],'multilabel'); assert a['probabilities']==b['probabilities']
