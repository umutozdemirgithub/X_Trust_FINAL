import numpy as np
import pytest
from xtrust.science.supervised_filter import fit_supervised_filter

@pytest.mark.parametrize('method',['anova','chi2','mi_classification','f_regression','mi_regression'])
def test_signal(method):
    rng=np.random.default_rng(42)
    y=np.repeat([0,1],50)
    x=np.column_stack([y*10+rng.uniform(0,1,100),rng.uniform(0,1,100)])
    m=fit_supervised_filter(x,['signal','noise'],y,method=method)
    assert m.names==('signal',)
    assert m.transform([[100,200]],['signal','noise']).tolist()==[[100]]
    with pytest.raises(ValueError): m.transform([[100,200]],['noise','signal'])

@pytest.mark.parametrize('method,x,y,k',[
 ('chi2',[[-1,2],[1,3],[2,4],[3,5],[4,6]],[0,0,1,1,1],1),
 ('anova',[[1,2]]*5,[0,0,1,1,1],1),
 ('anova',[[1,2],[2,3],[3,4],[4,5],[5,6]],[0,0,0,0,1],1),
 ('f_regression',[[1,2]]*5,[1,2,3,4,5],3),
])
def test_reject(method,x,y,k):
    with pytest.raises(ValueError): fit_supervised_filter(x,['a','b'],y,method=method,k=k)
