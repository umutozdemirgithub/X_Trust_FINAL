import json
import pytest
from scipy.special import ndtri
from xtrust.science.quantile_transformation import fit_quantile_transform

@pytest.mark.parametrize('method', ['uniform','gaussian'])
def test_roundtrip(method):
    fitted = fit_quantile_transform([1,2,2,4,8], method)
    assert fitted.inverse_transform(fitted.transform([1,1.5,2,3,8])) == pytest.approx([1,1.5,2,3,8])
    assert fitted.inverse_transform(fitted.transform([-100,100])) == pytest.approx([1,8])

@pytest.mark.parametrize('method', ['uniform','gaussian'])
def test_frozen(method):
    fitted = fit_quantile_transform([1,2,3], method)
    before = json.dumps(fitted.provenance(), allow_nan=False)
    assert fitted.transform([2])[0] == fitted.transform([100,2,-100])[1]
    assert json.dumps(fitted.provenance(), allow_nan=False) == before
    assert fitted.transform([None,'']) == (None,'')

def test_midrank():
    assert fit_quantile_transform([1,2,2,4]).transform([1,2,4]) == pytest.approx([.125,.5,.875])
    assert fit_quantile_transform([1,2,2,4],'gaussian').transform([1,2,4]) == pytest.approx(ndtri([.125,.5,.875]))

@pytest.mark.parametrize('values', [[1,2],[1,1,1],[None,1,2]])
def test_invalid_data(values):
    with pytest.raises(ValueError): fit_quantile_transform(values)

def test_invalid_method():
    with pytest.raises(ValueError): fit_quantile_transform([1,2,3],'invalid')

def test_invalid_inverse():
    with pytest.raises(ValueError): fit_quantile_transform([1,2,3]).inverse_transform([1.1])
