import json
import pytest
from xtrust.science.outlier_clipping import fit_clipping
from xtrust.science.outlier_graphics import clipping_graphics, score_graphics


def test_clipping_graphics():
    a=[0,1,2,3,100,'']; rule=fit_clipping(a,'winsorize',lower_quantile=.2,upper_quantile=.8)
    d=clipping_graphics(a,rule.transform(a),rule)
    assert d['changed']==2 and d['unassessed']==1
    assert sum(d['histogram']['before'])==sum(d['histogram']['after'])==5
    json.dumps(d,allow_nan=False)


def test_pair_guard():
    a=[0,1,2,3,100]; rule=fit_clipping(a,'winsorize')
    with pytest.raises(ValueError): clipping_graphics(a,a,rule)


@pytest.mark.parametrize('direction,score',[('above',2.),('below',-2.)])
def test_score_graphics(direction,score):
    d=score_graphics([None,dict(score=score,outlier=True),dict(score=0.,outlier=False)],threshold=0,direction=direction)
    assert (d['assessed'],d['unassessed'],d['outliers'])==(2,1,1)
    assert d['points'][0]['index']==1
    json.dumps(d,allow_nan=False)


def test_score_guard():
    with pytest.raises(ValueError): score_graphics([dict(score=1,outlier=False)],threshold=0,direction='above')
