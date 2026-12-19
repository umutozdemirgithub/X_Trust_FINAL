import numpy as np
import pytest
from xtrust.science.multiple_imputation import fit_multiple, rubin_pool


def test_chains_reproducible_and_distinct():
    rng = np.random.default_rng(123)
    a = rng.normal(size=(60,3)); a[::5,0] = np.nan; a[::7,1] = np.nan
    model = fit_multiple(a,m=3,sweeps=3)
    assert model == fit_multiple(a,m=3,sweeps=3)
    completed = [np.array(c['completed_training']) for c in model['chains']]
    assert not np.array_equal(completed[0],completed[1])
    for c in completed:
        assert np.isfinite(c).all()
        np.testing.assert_array_equal(c[~np.isnan(a)],a[~np.isnan(a)])


def test_pool_reference():
    r = rubin_pool([1,2,3],[.5,.5,.5])
    assert r['estimate']==2 and r['within']==.5 and r['between']==1
    assert r['total']==pytest.approx(.5+4/3)


@pytest.mark.parametrize('q,u', [([1],[1]),([1,2],[1,-1]),([1,2],[1,np.nan])])
def test_invalid_pool(q,u):
    with pytest.raises(ValueError): rubin_pool(q,u)


def test_rank_deficiency():
    with pytest.raises(ValueError): fit_multiple(np.ones((10,3)))


def test_fold_transform_isolation():
    from xtrust.science.multiple_imputation import fit_transform_fold
    a = np.random.default_rng(7).normal(size=(80,3)); a[::5,0] = np.nan
    train, val = list(range(1,51)), list(range(51,71))
    first = fit_transform_fold(a,train,val,m=3,sweeps=2)
    b = a.copy(); b[50:,:] *= 100
    second = fit_transform_fold(b,train,val,m=3,sweeps=2)
    assert first['model'] == second['model']
    assert first['provenance'] == second['provenance']
    b = a.copy(); b[70:,:] *= 100
    assert first == fit_transform_fold(b,train,val,m=3,sweeps=2)
    with pytest.raises(ValueError): fit_transform_fold(a,train,[1,51])


def test_stochastic_replay():
    import json
    from xtrust.science.multiple_imputation import transform_multiple
    a = np.random.default_rng(8).normal(size=(60,3)); a[::5,0] = np.nan
    model = json.loads(json.dumps(fit_multiple(a,m=3,sweeps=2)))
    x = a[:10].copy(); out = transform_multiple(x,model)
    assert out == transform_multiple(x,model)
    assert out != transform_multiple(x,model,seed=43)
    for c in out: np.testing.assert_array_equal(np.array(c)[~np.isnan(x)],x[~np.isnan(x)])
    x[1,0] = np.nan
    changed = transform_multiple(x,model)
    for c,d in zip(out,changed): np.testing.assert_array_equal(np.array(c)[0],np.array(d)[0])
    model['chains'][0]['equations'][0]['sigma'] = -1
    with pytest.raises(ValueError): transform_multiple(x,model)
