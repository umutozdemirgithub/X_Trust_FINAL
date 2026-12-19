import pytest
import numpy as np
from scipy import stats
from xtrust.science.power_transformation import fit_power_transform

@pytest.mark.parametrize('method,xs', [('boxcox',[1,2,4,8,16]),('yeojohnson',[-5,-1,0,2,9])])
def test_optimized_reference(method,xs):
    f=fit_power_transform(xs,method)
    expected,lmbda=getattr(stats,method)(xs)
    assert f.lmbda == pytest.approx(lmbda)
    assert f.transform(xs)==pytest.approx(expected)
    assert f.inverse_transform(expected)==pytest.approx(xs)
    before=f.provenance()
    f.transform([100])
    assert f.provenance()==before

@pytest.mark.parametrize('lmbda',[0,1,2,-1])
def test_fixed_lambda(lmbda):
    xs=[-4,-1,0,1,5]
    f=fit_power_transform(xs,lmbda=lmbda)
    assert f.transform(xs)==pytest.approx(stats.yeojohnson(xs,lmbda))
    assert f.inverse_transform(f.transform(xs))==pytest.approx(xs)
    assert f.transform(['',None])==('',None)

@pytest.mark.parametrize('xs,method,lmbda', [([0,1,2],'boxcox',None),([1,1,1],'boxcox',None),([1,2],'yeojohnson',None),([1,2,3],'bad',None),([1,2,3],'boxcox',float('nan'))])
def test_invalid(xs,method,lmbda):
    with pytest.raises(ValueError): fit_power_transform(xs,method,lmbda=lmbda)

def test_domain():
    f=fit_power_transform([1,2,3],'boxcox',lmbda=-1)
    with pytest.raises(ValueError): f.transform([0])
    with pytest.raises(ValueError): f.inverse_transform([2])
