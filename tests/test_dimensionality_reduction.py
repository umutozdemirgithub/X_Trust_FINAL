import numpy as np
import pytest
from xtrust.science.dimensionality_reduction import fit_reduction

X=np.random.default_rng(42).normal(size=(40,4))
C=('a','b','c','d')

@pytest.mark.parametrize('method',['pca','kernel_pca','svd'])
def test_frozen_transform(method):
    model=fit_reduction(X,C,method=method)
    a=model.transform(X[:3],C)
    model.transform(X[3:]*100,C)
    np.testing.assert_allclose(a,model.transform(X[:3],C))
    assert a.shape==(3,2)
    assert len(model.names)==2
    assert len(model.explained_variance_ratio)==(0 if method=='kernel_pca' else 2)
    with pytest.raises(ValueError): model.transform(X[:3],C[::-1])

@pytest.mark.parametrize('kwargs',[{'components':0},{'components':5},{'method':'bad'},{'method':'kernel_pca','gamma':-1}])
def test_invalid(kwargs):
    with pytest.raises(ValueError): fit_reduction(X,C,**kwargs)

def test_constant():
    with pytest.raises(ValueError): fit_reduction(np.ones((10,4)),C)
