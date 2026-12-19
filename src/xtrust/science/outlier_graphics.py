"""Descriptive chart payloads; callers must supply the declared partition."""
import numpy as np
from xtrust.science.statistics import number
from xtrust.science.missingness_graphics import distribution_details


def clipping_graphics(before, after, rule):
    a, b = list(before), list(after)
    if len(a) != len(b) or len(a) > 50000 or tuple(b) != rule.transform(a):
        raise ValueError('Invalid paired clipping observations')
    x = [n for v in a if (n := number(v)) is not None]
    y = [n for v in b if (n := number(v)) is not None]
    if not x or not np.isfinite(max(x+y)-min(x+y)):
        raise ValueError('Invalid distribution range')
    edges = np.linspace(min(x+y), max(x+y), 17)
    if edges[0] == edges[-1]:
        edges = np.array([edges[0], edges[-1]])
    def box(v):
        q = np.quantile(v, [.25,.5,.75]); lo, hi = q[0]-1.5*(q[2]-q[0]), q[2]+1.5*(q[2]-q[0])
        return dict(quartiles=q.tolist(), whiskers=[min(n for n in v if n>=lo),max(n for n in v if n<=hi)])
    return dict(rows=len(a), assessed=len(x), unassessed=len(a)-len(x),
                changed=sum(v!=w for v,w in zip(x,y)), below=sum(v<rule.lower for v in x), above=sum(v>rule.upper for v in x),
                bounds=[rule.lower,rule.upper], boxplot=dict(before=box(x),after=box(y)),
                histogram=dict(edges=edges.tolist(),before=np.histogram(x,edges)[0].tolist(),after=np.histogram(y,edges)[0].tolist()),
                **distribution_details(x,y))


def score_graphics(results, *, threshold, direction):
    if direction not in ('above','below') or not np.isfinite(threshold):
        raise ValueError('Invalid score threshold')
    results=list(results)
    if len(results)>50000: raise ValueError('Too many observations')
    scores=[]; points=[]
    for i,r in enumerate(results):
        if r is None: continue
        s=number(r['score'])
        if s is None or type(r['outlier']) is not bool or r['outlier'] != (s>threshold if direction=='above' else s<threshold):
            raise ValueError('Invalid score or decision')
        scores.append(s); points.append(dict(index=i,score=s,outlier=r['outlier']))
    if scores and not np.isfinite(max(scores)-min(scores)): raise ValueError('Invalid score range')
    counts,edges=np.histogram(scores,bins=16) if scores else ([],[])
    return dict(threshold=float(threshold),direction=direction,assessed=len(scores),unassessed=len(results)-len(scores),outliers=sum(p['outlier'] for p in points),points=points[:1000],histogram=dict(edges=list(edges),counts=[int(n) for n in counts]))
