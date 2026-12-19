"""Exploratory distribution and anomaly diagnostics; never modifies input."""
import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from xtrust.science.statistics import number


def normal_distribution(rows, column):
    x = np.array([v for r in rows if (v := number(r[column])) is not None])
    if len(x) < 5 or len(x) > 50000 or np.ptp(x) == 0:
        return {'n': len(x), 'available': False}
    z = np.sort((x-x.mean())/x.std(ddof=1))
    p = (np.arange(len(x))+.5)/len(x)
    # Normal-family Anderson-Darling statistic and SciPy 1.17 finite-sample
    # critical values. Keep the existing critical-value contract independent
    # of SciPy's deprecated AndersonResult attributes.
    n = len(z)
    weights = (2*np.arange(1,n+1)-1)/n
    statistic = -n - np.sum(weights*(stats.norm.logcdf(z)+stats.norm.logsf(z)[::-1]))
    critical = np.round(np.array([.561,.631,.752,.873,1.035])/(1+.75/n+2.25/n**2),3)
    return {'n':len(x), 'available':True, 'anderson':{'statistic':float(statistic),
            'critical_values':critical.tolist(), 'significance_levels':[15,10,5,2.5,1]},
            'qq':{'theoretical':stats.norm.ppf(p).tolist(),'observed':z.tolist()},
            'pp':{'theoretical':stats.norm.cdf(z).tolist(),'observed':p.tolist()}}


def anomaly_comparison(rows, columns, contamination=.05, neighbors=20, alpha=.01, seed=42):
    if not 0 < contamination <= .5 or not 0 < alpha < 1 or not isinstance(neighbors,int) or neighbors<2:
        raise ValueError('Invalid anomaly settings')
    if not columns or len(set(columns)) != len(columns) or len(columns)>50 or len(rows)>50000:
        raise ValueError('Invalid columns or resource budget')
    pairs = [(i,[number(r[c]) for c in columns]) for i,r in enumerate(rows)]
    valid = [(i,v) for i,v in pairs if all(x is not None for x in v)]
    if len(valid)<5: raise ValueError('At least five complete rows required')
    indices,x=zip(*valid); x=np.asarray(x,dtype=float)
    scale=x.std(axis=0); active=scale>0
    if not active.any(): raise ValueError('All features constant')
    z=(x[:,active]-x[:,active].mean(axis=0))/scale[active]
    iso=IsolationForest(contamination=contamination,random_state=seed,n_jobs=1).fit_predict(z)
    lof=LocalOutlierFactor(n_neighbors=min(neighbors,len(z)-1),contamination=contamination).fit_predict(z)
    cov=np.atleast_2d(np.cov(z,rowvar=False)); rank=np.linalg.matrix_rank(cov)
    d=np.einsum('ij,jk,ik->i',z,np.linalg.pinv(cov),z)
    threshold=float(stats.chi2.ppf(1-alpha,rank))
    flags={'isolation_forest':iso==-1,'lof':lof==-1,'mahalanobis':d>threshold}
    return {'complete_rows':list(indices),'excluded_rows':len(rows)-len(valid),'rank':int(rank),
            'mahalanobis_threshold':threshold,'methods':{k:[i for i,f in zip(indices,v) if f] for k,v in flags.items()},
            'consensus':[i for i,f in zip(indices,sum(v.astype(int) for v in flags.values())) if f>=2],
            'caveat':'Exploratory in-sample flags; chi-square threshold is approximate under multivariate normality; not deletion advice.'}
