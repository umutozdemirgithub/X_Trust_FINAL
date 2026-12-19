import pytest
import numpy as np
from xtrust.science.distribution import normal_distribution, anomaly_comparison

def test_normal():
    rows=[[str(x)] for x in np.random.default_rng(42).normal(size=100)]
    r=normal_distribution(rows,0)
    assert r['available'] and len(r['qq']['observed'])==100
    assert len(r['anderson']['critical_values'])==5

def test_constant():
    assert not normal_distribution([['1']]*10,0)['available']

def test_anomalies():
    rows=np.random.default_rng(42).normal(size=(100,2)).tolist()+[[100,100],['',0]]
    r=anomaly_comparison(rows,[0,1]); assert r==anomaly_comparison(rows,[0,1])
    assert 100 in r['consensus'] and 101 not in r['complete_rows']

def test_singular():
    r=anomaly_comparison([[i,i,1] for i in range(20)],[0,1,2]); assert r['rank']==1

def test_invalid():
    with pytest.raises(ValueError): anomaly_comparison([[1]]*10,[0])
    with pytest.raises(ValueError): anomaly_comparison([[1]]*10,[0],contamination=0)

@pytest.mark.parametrize('n',[5,30,100,1000])
def test_anderson_reference(n):
    import warnings
    from scipy import stats
    x=np.random.default_rng(n).normal(size=n)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', FutureWarning)
        reference=stats.anderson(x,dist='norm')
    with warnings.catch_warnings():
        warnings.simplefilter('error', FutureWarning)
        actual=normal_distribution([[v] for v in x],0)['anderson']
    assert actual['statistic']==pytest.approx(reference.statistic,abs=1e-10)
    assert actual['critical_values']==pytest.approx(reference.critical_values)
    assert actual['significance_levels']==list(reference.significance_level)
