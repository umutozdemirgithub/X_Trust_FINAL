import pytest
from xtrust.science.outlier_clipping import fit_clipping


@pytest.mark.parametrize('method', ['winsorize','clip_iqr','clip_zscore','clip_mad'])
def test_frozen_clipping(method):
    rule = fit_clipping(range(20), method)
    values = [-1000, 10, 1000, '', 'nan', 'inf']
    assert rule.transform(values) == (rule.lower, 10, rule.upper, '', 'nan', 'inf')
    assert rule.transform([100000]) == (rule.upper,)
    assert rule.provenance()['fit_scope'] == 'train_only'
    assert values[0] == -1000


def test_quantile_bounds():
    rule = fit_clipping([0,10,20,30,40], 'winsorize', lower_quantile=.25, upper_quantile=.75)
    assert (rule.lower,rule.upper) == (10,30)


@pytest.mark.parametrize('values,method,kwargs', [([1,2], 'winsorize', {}), ([1]*5,'clip_mad',{}), (range(5),'winsorize',{'lower_quantile':.9,'upper_quantile':.1}), (range(5),'unknown',{}), (range(5),'clip_iqr',{'threshold':0})])
def test_reject_invalid(values,method,kwargs):
    with pytest.raises(ValueError):
        fit_clipping(values,method,**kwargs)
