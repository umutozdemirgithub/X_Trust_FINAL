import numpy as np
import pytest
from xtrust.science.model_based_selection import fit_model_selection

@pytest.fixture
def data():
    x=np.random.default_rng(42).normal(size=(100,4))
    return x,('a','b','c','d'),10*x[:,0]

@pytest.mark.parametrize('method,task',[('lasso','regression'),('elasticnet','regression'),('l1_logistic','classification'),('random_forest','regression'),('random_forest','classification'),('extra_trees','regression'),('extra_trees','classification')])
def test_selection(data,method,task):
    x,c,y=data
    if task=='classification': y=(y>0).astype(int)
    r=fit_model_selection(x,c,y,method=method,task=task)
    assert r.names==('a',)
    np.testing.assert_array_equal(r.transform(x[:3],c),x[:3,:1])
    with pytest.raises(ValueError): r.transform(x,c[::-1])

@pytest.mark.parametrize('kwargs',[{'k':0},{'alpha':0},{'method':'invalid'},{'alpha':1e6}])
def test_invalid(data,kwargs):
    x,c,y=data
    with pytest.raises(ValueError): fit_model_selection(x,c,y,**kwargs)
