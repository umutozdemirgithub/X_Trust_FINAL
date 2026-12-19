import numpy as np
import pytest
from xtrust.science.covariance_outliers import fit_covariance_detector

@pytest.mark.parametrize('method',['mahalanobis','mcd','elliptic_envelope','pca'])
def test_frozen_scores(method):
    x=np.random.default_rng(42).normal(size=(100,2))
    d=fit_covariance_detector(x,method)
    a=d.evaluate([[0,0],[100,-100],[None,0]])
    assert a[1]['outlier'] and a[2] is None
    assert d.evaluate([[0,0]])[0]==a[0]
    assert d.n_training==100

@pytest.mark.parametrize('method',['mahalanobis','mcd','elliptic_envelope','pca'])
def test_singular(method):
    with pytest.raises(ValueError):
        fit_covariance_detector([[i,i] for i in range(20)],method)

def test_invalid_components():
    with pytest.raises(ValueError):
        fit_covariance_detector(np.random.default_rng(1).normal(size=(20,2)), 'pca', components=2)
