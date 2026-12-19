import numpy as np
import pytest
from xtrust.science.shadow_selection import fit_shadow_selection

@pytest.fixture
def data():
    x=np.random.default_rng(42).normal(size=(160,4)); return x,('a','b','c','d'),10*x[:,0]

@pytest.mark.parametrize('method',['shadow','permutation'])
@pytest.mark.parametrize('task',['regression','classification'])
def test_signal(data,method,task):
    x,c,y=data
    if task=='classification': y=(y>0).astype(int)
    r=fit_shadow_selection(x,c,y,method=method,task=task,repeats=3,k=1)
    assert r.names==('a',)
    assert r==fit_shadow_selection(x,c,y,method=method,task=task,repeats=3,k=1)
    np.testing.assert_array_equal(r.transform(x[:3],c),x[:3,:1])
    with pytest.raises(ValueError): r.transform(x,c[::-1])

@pytest.mark.parametrize('kwargs',[{'repeats':2},{'k':0},{'method':'bad'},{'task':'bad'}])
def test_invalid(data,kwargs):
    with pytest.raises(ValueError): fit_shadow_selection(*data,**kwargs)

def test_no_signal():
    with pytest.raises(ValueError): fit_shadow_selection(np.ones((30,2)),('a','b'),np.arange(30),repeats=3)


def test_binomial_decisions():
    from xtrust.science.shadow_selection import shadow_decisions
    decisions,p=shadow_decisions([20,0,10],20)
    assert decisions==('confirmed','rejected','tentative')
    assert p[0][0]<.05 and p[1][1]<.05
    assert shadow_decisions([3]*100,3)[0]==('tentative',)*100
    with pytest.raises(ValueError): shadow_decisions([21],20)

def test_binomial_selection(data):
    r=fit_shadow_selection(*data,method='shadow_binomial',repeats=20,k=1)
    assert r.names==('a',) and r.decisions[0]=='confirmed'
    assert len(r.pvalues)==4
