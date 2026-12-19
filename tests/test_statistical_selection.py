import numpy as np
import pytest
from xtrust.science.statistical_selection import fit_statistical_selection

@pytest.mark.parametrize('method',['anova','chi2','mi_classification','f_regression','mi_regression'])
def test_selection(method):
    rng=np.random.default_rng(42)
    y=np.repeat([0,1],50)
    x=np.column_stack([y*10+rng.random(100),rng.random(100),np.ones(100)])
    f=fit_statistical_selection(x,['signal','noise','constant'],y,method=method)
    assert f.names==('signal',)
    np.testing.assert_array_equal(f.transform([[99,2,3]],['signal','noise','constant']),[[99]])
    assert f.scores[2]==0
    with pytest.raises(ValueError): f.transform([[99,2,3]],['noise','signal','constant'])

@pytest.mark.parametrize('kwargs,target',[({'method':'chi2'},[0,0,1,1,1]),({'k':3},[0,0,1,1,1]),({},[0,0,0,0,0]),({'method':'bad'},[0,0,1,1,1]),({},[0,1])])
def test_invalid(kwargs,target):
    with pytest.raises(ValueError): fit_statistical_selection([[-1,1],[2,2],[3,3],[4,4],[5,5]],['a','b'],target,**kwargs)
