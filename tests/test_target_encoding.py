import pytest
from xtrust.science.target_encoding import fit_target, cross_fit_target

def test_smoothing():
    e=fit_target(['a','a','b'],[0,0,9],smoothing=1)
    assert e.transform(['a','b','new']) == (1,6,3)

def test_oof_unique():
    x=['a','b','c','d']; y=[1,2,3,4]
    folds=[([2,3],[0,1]),([0,1],[2,3])]
    out,e=cross_fit_target(x,y,folds)
    assert out==(3.5,3.5,1.5,1.5)
    assert e.transform(['new'])==(2.5,)
    assert cross_fit_target(x,[100,2,3,4],folds)[0][0]==out[0]

def test_binary():
    assert fit_target(['a','b'],[0,1],task='binary',smoothing=0).transform(['a','b'])==(0,1)
    with pytest.raises(ValueError): fit_target(['a'],[2],task='binary')

@pytest.mark.parametrize('folds', [[([0],[0,1])],[([0],[1])],[([2],[0,1])],[([0,0],[1])]])
def test_bad_folds(folds):
    with pytest.raises(ValueError): cross_fit_target(['a','b'],[1,2],folds)

def test_missing():
    e=fit_target([None,'a'],[2,4],smoothing=0)
    assert e.transform([None,'unknown'])==(2,3)
