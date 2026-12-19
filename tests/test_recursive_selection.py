import numpy as np
import pytest
from xtrust.science.recursive_selection import fit_recursive_selection

@pytest.fixture
def data():
    x=np.random.default_rng(42).normal(size=(80,4))
    return x, ('a','b','c','d'), 10*x[:,0]

@pytest.mark.parametrize('task',['regression','classification'])
@pytest.mark.parametrize('method',['rfe','rfecv'])
def test_selection(data,task,method):
    x,c,y=data
    if task=='classification': y=(y>0).astype(int)
    result=fit_recursive_selection(x,c,y,task=task,method=method,k=1)
    assert 'a' in result.names
    assert result.transform(x[:3],c).shape==(3,len(result.indices))
    assert len(result.ranking)==4
    assert len(result.curve)==(4 if method=='rfecv' else 0)

def test_schema(data):
    x,c,y=data
    result=fit_recursive_selection(x,c,y)
    with pytest.raises(ValueError): result.transform(x,c[::-1])

@pytest.mark.parametrize('kwargs',[{'k':0},{'method':'invalid'},{'method':'rfecv','folds':1}])
def test_invalid(data,kwargs):
    x,c,y=data
    with pytest.raises(ValueError): fit_recursive_selection(x,c,y,**kwargs)
