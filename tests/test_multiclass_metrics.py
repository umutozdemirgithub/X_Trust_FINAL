import pytest
from xtrust.science.multiclass_metrics import evaluate

def test_perfect():
    r=evaluate(['z','a','b'],['z','a','b'],['z','a','b'],[[1,0,0],[0,1,0],[0,0,1]])
    assert r['metrics']['ROC-AUC (macro OvR)']==1
    assert r['metrics']['Log Loss']==0
    assert r['confusion']==[[1,0,0],[0,1,0],[0,0,1]]

def test_missing_class():
    assert evaluate(['a','b'],['a','b'],['a','b','c'],[[1,0,0],[0,1,0]])['metrics']['ROC-AUC (macro OvR)'] is None

@pytest.mark.parametrize('p', [[[1,1,0]], [[-1,1,1]], [[float('nan'),0,1]]])
def test_invalid(p):
    with pytest.raises(ValueError): evaluate(['a'],['a'],['a','b','c'],p)
