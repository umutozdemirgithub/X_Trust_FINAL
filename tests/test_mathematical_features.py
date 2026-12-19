import numpy as np
import pytest
from xtrust.science.mathematical_features import fit_mathematical

@pytest.mark.parametrize('method,value,expected', [('log',1,0),('log1p',0,0),('sqrt',4,2),('square',-3,9),('reciprocal',2,.5),('signed_log1p',-1,-np.log(2)),('abs',-2,2),('exp',0,1)])
def test_math(method,value,expected):
    s=fit_mathematical(['x'], [('x',method)])
    assert s.transform([[value]], ['x'])[0,0] == pytest.approx(expected)

@pytest.mark.parametrize('method,value',[('log',0),('log1p',-1),('sqrt',-1),('reciprocal',0),('exp',1000),('square',1e308),('abs',np.nan)])
def test_invalid(method,value):
    with pytest.raises(ValueError):
        fit_mathematical(['x'], [('x',method)]).transform([[value]], ['x'])

def test_schema():
    s=fit_mathematical(['a','b'], [('b','square'),('a','abs')])
    assert s.names == ('math:1:square','math:0:abs')
    np.testing.assert_array_equal(s.transform([[-2,3]], ['a','b']), [[9,2]])
    with pytest.raises(ValueError): s.transform([[3,-2]], ['b','a'])
    with pytest.raises(ValueError): fit_mathematical(['a'], [('a','abs')]*2)
    with pytest.raises(ValueError): fit_mathematical(['a'], [('a','abs'),('a','square')],max_features=1)
