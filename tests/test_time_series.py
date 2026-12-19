import numpy as np
import pandas as pd
import pytest
from xtrust.science.time_series import time_series_analysis

def test_periodic():
    t=pd.date_range('2020',periods=128,freq='s'); x=np.sin(2*np.pi*np.arange(128)/16)
    r=time_series_analysis(t,x,period=16)
    assert r['status']=='ok' and r['acf'][16]>.8
    assert r['frequency_hz'][np.argmax(r['psd'])]==pytest.approx(1/16)
    if r['stationarity_status']=='available':
        assert 'adf' in r['stationarity']; assert np.allclose(sum(np.array(r['stl'][k]) for k in ('trend','seasonal','residual')),x)

def test_irregular_and_missing():
    t=pd.date_range('2020',periods=8,freq='s'); x=np.arange(8,dtype=float)
    assert time_series_analysis(t.delete(3),x[:-1])['status']=='unavailable'
    x[2]=np.nan; assert time_series_analysis(t,x)['status']=='unavailable'

def test_constant_and_duplicates():
    t=pd.date_range('2020',periods=8,freq='s'); assert time_series_analysis(t,np.ones(8))['status']=='unavailable'
    assert time_series_analysis([t[0]]*8,np.arange(8))['duplicate_timestamps']==7


def test_lagged_relationship_direction():
    from xtrust.science.time_series import lagged_relationship
    x=np.random.default_rng(42).normal(size=128)
    y=np.r_[0.,0.,0.,x[:-3]]
    t=pd.date_range('2020',periods=len(x),freq='s')
    r=lagged_relationship(t,x,y,max_lag=8)
    assert max(r['lags'],key=lambda v:abs(v['correlation']))['lag']==3
    assert lagged_relationship(t.delete(2),x[:-1],y[:-1])['status']=='unavailable'
    assert all(v['correlation'] is None for v in lagged_relationship(t,np.ones(len(x)),y)['lags'])

@pytest.mark.parametrize('lag',[-5,0,5])
def test_lag_reference(lag):
    from xtrust.science.time_series import lagged_relationship
    x=np.random.default_rng(123).normal(size=200)
    y=np.roll(x,lag)
    t=pd.date_range('2020',periods=len(x),freq='s')
    r=lagged_relationship(t,x,y,max_lag=10)
    peak=max(r['lags'],key=lambda v:abs(v['correlation']))
    assert peak['lag']==lag
    assert peak['correlation']==pytest.approx(1)
    assert peak['n']==len(x)-abs(lag)
