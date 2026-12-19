import pytest
from xtrust.science.feature_stability import selection_stability,resample_stability
from xtrust.science.feature_advisor import feature_advisor
from xtrust.science.statistical_selection import fit_statistical_selection

def test_stability():
    r=selection_stability(['a','b','c'],[['a'],['b'],['a']])
    assert r['jaccard']==pytest.approx(1/3)
    assert r['kuncheva']==pytest.approx(0)
    assert r['frequency']['a']==pytest.approx(2/3)

def test_unequal():
    assert selection_stability(['a','b'],[['a'],['a','b']])['kuncheva'] is None

def test_invalid():
    with pytest.raises(ValueError): selection_stability(['a'],[['a'],['b']])

def test_resample():
    x=[[i, i%2] for i in range(12)]
    r=resample_stability(x,['a','b'],list(range(12)),lambda x,c,y:fit_statistical_selection(x,c,y,method='f_regression'),[list(range(8)),list(range(4,12))])
    assert r['consensus']==['a']

def test_advisor():
    assert feature_advisor([[1,2],[1,3]],['a','b'])['constant']==['a']
    assert not feature_advisor([[1,2],[1,3]],['a','b'],mode='expert')['suggestions']
