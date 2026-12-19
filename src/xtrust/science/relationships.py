"""Exploratory feature relationships, without mutating input or selecting features."""
import numpy as np
from scipy import stats
from sklearn.feature_selection import mutual_info_regression
from xtrust.science.statistics import number


def multicollinearity(rows, columns):
    if not 2 <= len(columns) <= 50 or len(set(columns)) != len(columns) or len(rows)>50000:
        raise ValueError('Invalid feature selection or resource budget')
    values = [[number(r[c]) for c in columns] for r in rows]
    x = np.asarray([r for r in values if all(v is not None and np.isfinite(v) for v in r)], dtype=float)
    if len(x) <= len(columns):
        raise ValueError('Complete observations must exceed feature count')
    sd = x.std(axis=0)
    active = np.flatnonzero(sd > 0)
    z = (x[:,active]-x[:,active].mean(axis=0))/sd[active]
    result = {c: {'vif':None,'tolerance':None,'status':'constant'} for c in columns}
    for j, c in enumerate(active):
        y = z[:,j]
        others = np.delete(z,j,axis=1)
        residual = y-others@np.linalg.lstsq(others,y,rcond=None)[0]
        tolerance = float(np.clip(residual@residual/(y@y),0,1))
        result[columns[c]] = {'vif':1/tolerance if tolerance>1e-12 else None,
                              'tolerance':tolerance,'status':'finite' if tolerance>1e-12 else 'singular'}
    rank = int(np.linalg.matrix_rank(z)) if len(active) else 0
    return {'n':len(x),'excluded_rows':len(rows)-len(x),'features':result,'rank':rank,
            'condition_number':float(np.linalg.cond(z)) if rank==len(columns) else None,
            'caveat':'Complete-case exploratory diagnostics; null VIF with singular status indicates numerical collinearity.'}


def numeric_relationship(rows, a, b, seed=42):
    if a==b or len(rows)>50000: raise ValueError('Invalid pair or resource budget')
    pairs = [(number(r[a]),number(r[b])) for r in rows]
    x = np.asarray([p for p in pairs if all(v is not None and np.isfinite(v) for v in p)])
    if len(x)<5 or np.any(np.ptp(x,axis=0)==0): return {'n':len(x),'available':False}
    u,v=x.T
    return {'n':len(x),'available':True,'pearson':float(stats.pearsonr(u,v)[0]),
            'spearman':float(stats.spearmanr(u,v)[0]),'kendall':float(stats.kendalltau(u,v)[0]),
            'mutual_information_nats':float(mutual_info_regression(u[:,None],v,random_state=seed)[0])}


def categorical_relationship(rows,a,b):
    if a==b or len(rows)>50000: raise ValueError('Invalid pair or resource budget')
    pairs=[(str(r[a]),str(r[b])) for r in rows if all(r[c] is not None and str(r[c]).strip() for c in (a,b))]
    u=sorted({p[0] for p in pairs}); v=sorted({p[1] for p in pairs})
    if min(len(u),len(v))<2: return {'n':len(pairs),'available':False}
    if len(u)*len(v)>10000: raise ValueError('Contingency table budget exceeded')
    ui={s:i for i,s in enumerate(u)}; vi={s:i for i,s in enumerate(v)}
    table=np.zeros((len(u),len(v)),dtype=int)
    for x,y in pairs: table[ui[x],vi[y]]+=1
    chi,p,_,expected=stats.chi2_contingency(table,correction=False)
    return {'n':len(pairs),'available':True,'cramers_v':float(np.sqrt(chi/(len(pairs)*min(len(u)-1,len(v)-1)))),
            'chi_square_p':float(p),'expected_below_5_fraction':float(np.mean(expected<5)),
            'caveat':'Uncorrected association; asymptotic p-value may be unreliable for sparse tables.'}
