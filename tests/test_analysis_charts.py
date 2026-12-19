import pytest
from xtrust.application.analysis_charts import analysis_charts
from xtrust.application.advanced_analysis import advanced_json
from test_locked_training import setup
import json


def test_real_dispatch():
    rows,p,_,lock=setup()
    for method in ('quality','normality','numeric','vif','pca'):
        r=json.loads(advanced_json(rows,p,lock,method,0,1))
        assert r['charts'] and all(c['points'] for c in r['charts'])


def test_signed_and_bounded():
    r=dict(scope='train_only',method='time',result=dict(acf=[1,-.5,None],fft_frequency_hz=list(range(2000)),fft_magnitude=list(range(2000))))
    a,b=analysis_charts(r)
    assert a['points']==[[0,1],[1,-.5]]
    assert len(b['points'])==1000 and b['points'][-1]==[1999,1999]


def test_unavailable_and_scope():
    assert analysis_charts(dict(scope='train_only',method='umap',result=dict(available=False)))==[]
    with pytest.raises(ValueError): analysis_charts(dict(scope='test'))
