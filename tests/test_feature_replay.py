import json
import numpy as np
import pytest
from xtrust.science.feature_fold import fit_feature_fold
from xtrust.science.feature_replay import freeze_feature_fold, replay_feature_fold

@pytest.mark.parametrize('steps', [[{'kind':'polynomial'}], [{'kind':'mathematical','operations':[('a','square')]}], [{'kind':'filter'}], [{'kind':'reduction','method':'pca','components':1}], [{'kind':'reduction','method':'svd','components':1}], [{'kind':'reduction','method':'kernel_pca','components':1}], [{'kind':'statistical','method':'f_regression','k':1}]])
def test_roundtrip(steps):
    x=np.random.default_rng(42).uniform(1,5,(30,2)); y=x[:,0]*2
    f=fit_feature_fold(x,['a','b'],y,range(20),range(20,30),steps)
    e=json.loads(json.dumps(freeze_feature_fold(f)))
    a,n=replay_feature_fold(e,x[20:],['a','b'])
    np.testing.assert_allclose(a,f['validation'],atol=1e-10)
    assert n==f['columns']
    with pytest.raises(ValueError): replay_feature_fold(e,x[20:],['b','a'])
    e['payload']['version']=2
    with pytest.raises(ValueError): replay_feature_fold(e,x[20:],['a','b'])


def test_rbf_invalid_state():
    from xtrust.science.feature_replay import _digest
    x=np.random.default_rng(42).normal(size=(30,3))
    f=fit_feature_fold(x,['a','b','c'],x[:,0],range(20),range(20,30),[{'kind':'reduction','method':'kernel_pca'}])
    e=freeze_feature_fold(f)
    e['payload']['steps'][0]['gamma']=-1
    e['sha256']=_digest(e['payload'])
    with pytest.raises(ValueError): replay_feature_fold(e,x[20:],['a','b','c'])
