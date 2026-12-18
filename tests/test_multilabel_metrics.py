import pytest
from xtrust.science.multilabel_metrics import evaluate

def test_perfect():
    y=[[1,1],[0,1],[1,0],[0,0]]
    r=evaluate(y,y,['a','b'],y)
    assert r['metrics']['Subset Accuracy']==1
    assert r['metrics']['Hamming Loss']==0
    assert r['metrics']['F1 (micro)']==1
    assert r['per_label'][0]['roc_auc']==1

def test_constant_label():
    r=evaluate([[1,0],[1,1]],[[1,0],[1,0]],['a','b'],[[.8,.2],[.9,.3]])
    assert r['per_label'][0]['roc_auc'] is None
    assert r['metrics']['Hamming Loss']==.25

@pytest.mark.parametrize('y,p,labels,s', [([[2,0]],[[1,0]],['a','b'],None),([[1,0]],[[1,0]],['a','a'],None),([[1,0]],[[1,0]],['a','b'],[[1.2,0]]),([[1,0]],[[1]],['a','b'],None)])
def test_invalid(y,p,labels,s):
    with pytest.raises(ValueError): evaluate(y,p,labels,s)
