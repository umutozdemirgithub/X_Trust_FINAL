import json
import pytest
from xtrust.science.affine_scaling import fit_affine_scale

@pytest.mark.parametrize('method', ['standard','minmax','maxabs'])
def test_roundtrip(method):
    fitted = fit_affine_scale([-2, 0, 4], method)
    assert fitted.inverse_transform(fitted.transform([-10, 3, 20])) == pytest.approx([-10,3,20])
    assert fitted.transform([None]) == (None,)
    assert json.loads(json.dumps(fitted.provenance()))['fit_scope'] == 'train_only'

def test_standard():
    assert fit_affine_scale([1,3]).transform([1,3,5]) == pytest.approx([-1,1,3])

def test_minmax():
    assert fit_affine_scale([2,4], 'minmax', feature_range=(-1,1)).transform([2,4,6]) == pytest.approx([-1,1,3])

def test_maxabs():
    assert fit_affine_scale([-4,2], 'maxabs').transform([-4,2,8]) == pytest.approx([-1,.5,2])

@pytest.mark.parametrize('method,values', [('standard',[2,2]),('minmax',[2,2]),('maxabs',[0,0])])
def test_degenerate(method,values):
    with pytest.raises(ValueError): fit_affine_scale(values,method)

def test_invalid():
    with pytest.raises(ValueError): fit_affine_scale([1,2],'minmax',feature_range=(1,0))
    with pytest.raises(ValueError): fit_affine_scale([1,2],'standard',feature_range=(0,1))
    with pytest.raises(ValueError): fit_affine_scale([None,1])
