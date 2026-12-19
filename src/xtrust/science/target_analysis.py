"""Exploratory target inference; callers must supply development rows only."""
from collections import Counter
import numpy as np
from scipy import stats
from xtrust.science.statistics import number


def _finite(v):
    x = number(v)
    return x if x is not None and np.isfinite(x) else None


def target_summary(rows, target, task):
    if len(rows)>50000 or task not in ('regression','classification'):
        raise ValueError('Invalid task or resource budget')
    if task=='classification':
        counts=Counter(str(r[target]) for r in rows if r[target] is not None and str(r[target]).strip())
        n=sum(counts.values())
        return dict(n=n, excluded=len(rows)-n, counts=dict(counts), imbalance_ratio=max(counts.values())/min(counts.values()) if n else None)
    x=[v for r in rows if (v:=_finite(r[target])) is not None]
    return dict(n=len(x), excluded=len(rows)-len(x), mean=float(np.mean(x)) if x else None, median=float(np.median(x)) if x else None, std=float(np.std(x,ddof=1)) if len(x)>1 else None)


def group_inference(rows, numeric, category):
    if numeric==category or len(rows)>50000: raise ValueError('Invalid pair or resource budget')
    groups={}
    for r in rows:
        x=_finite(r[numeric]); c=r[category]
        if x is not None and c is not None and str(c).strip(): groups.setdefault(str(c),[]).append(x)
    n=sum(map(len,groups.values()))
    if len(groups)>50: raise ValueError('Group budget exceeded')
    out=dict(n=n, excluded=len(rows)-n, group_sizes={k:len(v) for k,v in groups.items()}, tests={}, caveat='Exploratory independent observations; ANOVA assumes equal variances; Welch does not. Rank tests do not generally test equality of medians.')
    if len(groups)<2 or min(map(len,groups.values()))<2: return out
    g=[np.asarray(groups[k],float) for k in sorted(groups)]
    allx=np.concatenate(g); total=float(np.sum((allx-allx.mean())**2))
    if total==0: return out
    within=sum(float(np.sum((v-v.mean())**2)) for v in g)
    out['eta_squared']=float(np.clip(1-within/total,0,1))
    def add(name,result):
        s,p=map(float,result)
        if np.isfinite(s) and np.isfinite(p): out['tests'][name]={'statistic':s,'p':p}
    if within>0: add('anova',stats.f_oneway(*g))
    add('kruskal',stats.kruskal(*g))
    if len(g)==2:
        a,b=g
        if a.var(ddof=1)+b.var(ddof=1)>0: add('welch',stats.ttest_ind(a,b,equal_var=False))
        add('mann_whitney',stats.mannwhitneyu(a,b,alternative='two-sided'))
        pooled=np.sqrt(within/(n-2))
        out['cohen_d']=float((a.mean()-b.mean())/pooled) if pooled>0 else None
        out['contrast_order']=sorted(groups)
    return out


def fdr_bh(pvalues):
    p=np.asarray(pvalues,dtype=float)
    if p.ndim!=1 or not np.all(np.isfinite(p)) or np.any((p<0)|(p>1)): raise ValueError('Invalid p-values')
    if not len(p): return []
    order=np.argsort(p); ranked=p[order]*len(p)/np.arange(1,len(p)+1)
    q=np.empty_like(p); q[order]=np.minimum(1,np.minimum.accumulate(ranked[::-1])[::-1])
    return q.tolist()
