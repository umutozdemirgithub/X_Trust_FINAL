import pytest
from xtrust.science.robust_scaling import fit_robust_scale

@pytest.mark.parametrize('method', ['iqr','mad'])
def test_roundtrip_and_frozen_fit(method):
    rule = fit_robust_scale([1,2,3,4,100], method)
    before = rule.provenance()
    values = [2,10000,-10000]
    assert rule.inverse_transform(rule.transform(values)) == pytest.approx(values)
    assert rule.provenance() == before
    assert rule.center == 3
    assert rule.transform(['',None,'nan']) == ('',None,'nan')

def test_custom_quantiles():
    rule = fit_robust_scale([0,1,2,3,4], quantile_range=(0,1))
    assert rule.scale == 4
    assert rule.transform([0,4]) == (-.5,.5)

@pytest.mark.parametrize('values,method,kwargs', [([1,1,1,1],'iqr',{}),([1,1,1,1],'mad',{}),([1,2,3],'iqr',{}),([1,2,3,4],'iqr',{'quantile_range':(.8,.2)}),([1,2,3,4],'mad',{'quantile_range':(.1,.9)}),([1,2,3,4],'unknown',{})])
def test_invalid(values,method,kwargs):
    with pytest.raises(ValueError):
        fit_robust_scale(values,method,**kwargs)
