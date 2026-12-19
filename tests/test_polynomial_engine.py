import numpy as np
import pytest
from xtrust.science.feature_engineering import fit_polynomial


def test_polynomial():
    p = fit_polynomial(['a','b'])
    np.testing.assert_array_equal(p.transform([[2,3]], ['a','b']), [[2,3,4,6,9]])
    assert len(set(p.names)) == 5


def test_interactions():
    p = fit_polynomial(['a','b'], interaction_only=True)
    np.testing.assert_array_equal(p.transform([[2,3]], ['a','b']), [[2,3,6]])


def test_budget():
    with pytest.raises(ValueError):
        fit_polynomial([str(i) for i in range(100)], degree=4)

@pytest.mark.parametrize('rows,columns', [([[1,2]],['b','a']), ([[1,float('nan')]],['a','b']), ([[1e308,2]],['a','b'])])
def test_invalid(rows, columns):
    with pytest.raises(ValueError):
        fit_polynomial(['a','b']).transform(rows, columns)
