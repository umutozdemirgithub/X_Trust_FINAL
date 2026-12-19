import copy,json
import numpy as np
import pytest
from xtrust.science.feature_space import feature_space


def test_pca():
    rows=[[i,2*i,i%3,1] for i in range(30)]+[[None,2,3,1]]
    before=copy.deepcopy(rows); r=feature_space(rows,[0,1,2,3]); assert rows==before
    assert r['excluded_rows']==1 and r['constant_features']==[3]
    assert np.shape(r['embedding'])==(30,2) and np.shape(r['loadings'])==(3,2)
    assert sum(r['explained_variance_ratio'])==pytest.approx(1)
    json.dumps(r,allow_nan=False)


def test_tsne():
    rows=np.random.default_rng(4).normal(size=(40,4)).tolist()
    a=feature_space(rows,[0,1,2,3],'tsne',3,perplexity=5)
    b=feature_space(rows,[0,1,2,3],'tsne',3,perplexity=5)
    assert np.shape(a['embedding'])==(40,3)
    assert np.allclose(a['embedding'],b['embedding'])


def test_invalid():
    with pytest.raises(ValueError): feature_space([[1,2]]*10,[0,1])
    with pytest.raises(ValueError): feature_space([[i,i*i] for i in range(10)],[0,1],'tsne')


def test_umap_optional(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules,'umap',None)
    r=feature_space([[i,i*i] for i in range(30)],[0,1],'umap')
    assert not r['available'] and 'embedding' not in r
