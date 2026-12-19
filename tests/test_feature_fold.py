import numpy as np
import pytest
from xtrust.science.feature_fold import fit_feature_fold

def test_fold_frozen():
    x=[[i,i%2] for i in range(12)]; y=list(range(12)); steps=[{'kind':'statistical','method':'f_regression'}]
    a=fit_feature_fold(x,['a','b'],y,range(8),range(8,12),steps)
    y[8:]=[999]*4
    b=fit_feature_fold(x,['a','b'],y,range(8),range(8,12),steps)
    assert a['columns']==b['columns']==('a',)
    np.testing.assert_equal(a['validation'],b['validation'])

def test_overlap():
    with pytest.raises(ValueError,match='overlap'): fit_feature_fold([[1],[2],[3]],['a'],[1,2,3],[0,1],[1,2],[])

def test_chain():
    x=[[i,i%2] for i in range(12)]
    a=fit_feature_fold(x,['a','b'],range(12),range(8),range(8,12),[{'kind':'polynomial'},{'kind':'reduction','components':2}])
    assert a['train'].shape==(8,2) and a['validation'].shape==(4,2)

def test_inner_guard():
    with pytest.raises(ValueError,match='Inner protocol'): fit_feature_fold([[i] for i in range(8)],['a'],range(8),range(6),[6,7],[{'kind':'recursive','method':'rfecv'}],protocol='chronological')
