import numpy as np
import pytest
from xtrust.science.mice_regression import evaluate_fold


def test_fold_ols_pool_and_isolation():
    rng = np.random.default_rng(14)
    x = rng.normal(size=(80,3)); y = x @ [1,2,3] + rng.normal(size=80)
    x[::5,0] = np.nan
    train, val = list(range(1,51)), list(range(51,71))
    a = evaluate_fold(x,y,train,val,m=3,sweeps=2)
    assert len(a['coefficients']) == 4
    assert np.asarray(a['chain_predictions']).shape == (3,20)
    assert all(c['total'] >= c['within'] for c in a['coefficients'])
    x[70:] *= 100; y[70:] = np.nan
    assert a == evaluate_fold(x,y,train,val,m=3,sweeps=2)
    y[50:70] += 100
    b = evaluate_fold(x,y,train,val,m=3,sweeps=2)
    assert a['coefficients'] == b['coefficients']
    assert a['chain_predictions'] == b['chain_predictions']
    assert a['chain_mae'] != b['chain_mae']
    with pytest.raises(ValueError): evaluate_fold(x,y,train,[1,51])
