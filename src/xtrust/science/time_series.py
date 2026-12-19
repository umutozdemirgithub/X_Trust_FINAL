"""Development-only time-series diagnostics; no implicit imputation or resampling."""
import numpy as np
import pandas as pd
from scipy import signal


def time_series_analysis(timestamps, values, *, max_lag=20, period=None):
    if len(timestamps)!=len(values) or not 4<=len(values)<=50000:
        raise ValueError('Invalid sample count')
    if type(max_lag) is not int or not 1<=max_lag<=100:
        raise ValueError('Invalid lag budget')
    t=pd.to_datetime(timestamps, utc=True, errors='coerce')
    if t.isna().any(): raise ValueError('Invalid timestamps')
    x=np.asarray(values,dtype=float)
    if x.ndim!=1: raise ValueError('Expected one-dimensional values')
    dt=np.diff(t.as_unit("ns").asi8)/1e9
    regular=bool(np.all(dt>0) and np.allclose(dt,dt[0],rtol=1e-9,atol=0))
    out=dict(n=len(x), regular=regular, duplicate_timestamps=int(t.duplicated().sum()), non_increasing_steps=int(np.sum(dt<=0)), missing_values=int(np.sum(~np.isfinite(x))), status='unavailable')
    if not regular or not np.isfinite(x).all(): return out
    out['sample_interval_seconds']=float(dt[0])
    z=x-x.mean(); energy=float(z@z)
    if energy==0: return out
    k=min(max_lag,len(x)-1)
    acf=[float(z[:len(x)-i]@z[i:]/energy) for i in range(k+1)]
    # Yule-Walker partial autocorrelation with singularity guard.
    from scipy.linalg import solve_toeplitz
    pacf=[1.0]
    for i in range(1,min(k,len(x)//2-1)+1):
        try: v=float(solve_toeplitz(acf[:i],acf[1:i+1])[-1])
        except np.linalg.LinAlgError: v=None
        pacf.append(v if v is not None and np.isfinite(v) else None)
    f,p=signal.welch(x,fs=1/dt[0],nperseg=min(256,len(x)))
    out.update(status='ok',acf=acf,pacf=pacf,frequency_hz=f.tolist(),psd=p.tolist(),fft_frequency_hz=np.fft.rfftfreq(len(x),dt[0]).tolist(),fft_magnitude=np.abs(np.fft.rfft(z)).tolist())
    if period is not None and (type(period) is not int or not 2<=period<=min(1000,len(x)//2)):
        raise ValueError('Invalid seasonal period')
    # Optional dependency: never substitute a different test silently.
    try:
        from statsmodels.tsa.stattools import adfuller,kpss
        from statsmodels.tsa.seasonal import STL
    except ImportError:
        out['stationarity_status']='dependency_unavailable'; return out
    import warnings
    out['stationarity_status']='available'; out['stationarity']={}
    for name,fn in [('adf',lambda:adfuller(x, maxlag=min(20,len(x)//2-2),autolag='AIC')),('kpss',lambda:kpss(x,nlags='auto'))]:
        try:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter('always'); result=fn()
            out['stationarity'][name]=dict(statistic=float(result[0]),p=float(result[1]),warnings=[str(v.message) for v in w])
        except (ValueError,ZeroDivisionError,np.linalg.LinAlgError): out['stationarity'][name]=dict(status='unavailable')
    if period is not None:
        r=STL(x,period=period,robust=True).fit()
        out['stl']=dict(trend=r.trend.tolist(),seasonal=r.seasonal.tolist(),residual=r.resid.tolist())
    return out


def lagged_relationship(timestamps, predictor, target, *, max_lag=20):
    """Positive lag means predictor precedes target; descriptive, not causal."""
    if len(predictor)!=len(target) or len(timestamps)!=len(target) or not 4<=len(target)<=50000:
        raise ValueError('Invalid sample count')
    if type(max_lag) is not int or not 1<=max_lag<=100:
        raise ValueError('Invalid lag budget')
    t=pd.to_datetime(timestamps,utc=True,errors='coerce')
    if t.isna().any(): raise ValueError('Invalid timestamps')
    dt=np.diff(t.as_unit('ns').asi8)/1e9
    x,y=np.asarray(predictor,dtype=float),np.asarray(target,dtype=float)
    if x.ndim!=1 or y.ndim!=1: raise ValueError('Expected one-dimensional values')
    if not np.all(dt>0) or not np.allclose(dt,dt[0],rtol=1e-9,atol=0) or not np.isfinite(x).all() or not np.isfinite(y).all():
        return dict(status='unavailable',reason='Irregular sampling or missing values')
    results=[]
    k=min(max_lag,len(x)-3)
    for lag in range(-k,k+1):
        a,b=(x[:-lag],y[lag:]) if lag>0 else (x[-lag:],y[:lag]) if lag<0 else (x,y)
        r=float(np.corrcoef(a,b)[0,1]) if np.ptp(a)>0 and np.ptp(b)>0 else None
        results.append(dict(lag=lag,n=len(a),correlation=r if r is not None and np.isfinite(r) else None))
    return dict(status='ok',sample_interval_seconds=float(dt[0]),lags=results,interpretation='Positive lag: predictor precedes target; negative lag: future predictor, diagnostic only. Association is not causation.')
