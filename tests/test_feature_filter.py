import numpy as np
import pytest
from xtrust.science.feature_filter import fit_feature_filter


def test_variance_frozen():
    f = fit_feature_filter([[1,0],[1,2],[1,4]], ['a','b'])
    assert f.names == ('b',)
    np.testing.assert_array_equal(f.transform([[999,8]], ['a','b']), [[8]])

@pytest.mark.parametrize('method', ['pearson','spearman'])
def test_correlation(method):
    f = fit_feature_filter([[1,3,0],[2,2,1],[3,1,0]], ['a','b','c'], method=method)
    assert f.names == ('a','c')
    assert f.removed[0][:2] == ('b','a')


def test_spearman_nonlinear():
    f = fit_feature_filter([[1,1],[2,4],[3,9],[4,16]], ['a','b'], method='spearman')
    assert f.names == ('a',)

@pytest.mark.parametrize('rows,columns,kwargs', [([[1],[1]],['a'],{}), ([[1],[2]],['a'],{'threshold':-1}), ([[1],[float('nan')]],['a'],{}), ([[1,2],[3,4]],['a','a'],{}), ([[1],[2]],['a'],{'method':'bad'})])
def test_invalid(rows,columns,kwargs):
    with pytest.raises(ValueError):
        fit_feature_filter(rows,columns,**kwargs)


def test_schema():
    f = fit_feature_filter([[1,2],[3,4]], ['a','b'])
    with pytest.raises(ValueError):
        f.transform([[1,2]], ['b','a'])
