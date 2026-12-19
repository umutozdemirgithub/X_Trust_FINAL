import pytest
from xtrust.science.outlier_detection import fit_outlier_rule

@pytest.mark.parametrize('method', ['iqr','zscore','modified_zscore'])
def test_frozen_training_rule(method):
    train = list(range(20))
    rule = fit_outlier_rule(train,method)
    assert rule.detect([10,1000,-1000,'',float('nan'),float('inf')]) == (False,True,True,None,None,None)
    assert rule == fit_outlier_rule(train,method)
    assert train == list(range(20))
    assert rule.detect([rule.lower,rule.upper]) == (False,False)

@pytest.mark.parametrize('method', ['iqr','zscore','modified_zscore'])
def test_degenerate(method):
    assert fit_outlier_rule([1]*10,method).detect([100]) == (None,)
    assert fit_outlier_rule([1,'',2],method).status == 'insufficient_data'

@pytest.mark.parametrize('threshold',[0,-1,float('nan'),float('inf')])
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        fit_outlier_rule(range(10),'iqr',threshold)

def test_iqr_reference():
    r=fit_outlier_rule([0,1,2,3,4],'iqr')
    assert (r.lower,r.upper)==(-2,6)
