"""Selection stability on explicitly supplied training resamples."""
from itertools import combinations
import numpy as np


def selection_stability(columns, selections, *, consensus=.8):
    columns=tuple(columns)
    if not columns or len(set(columns))!=len(columns) or not 0<consensus<=1:
        raise ValueError('Invalid stability configuration')
    universe=set(columns); masks=[]
    for selection in selections:
        mask=set(selection)
        if not mask or not mask<=universe:
            raise ValueError('Invalid selection mask')
        masks.append(mask)
    if len(masks)<2: raise ValueError('At least two selections required')
    frequency={c:sum(c in m for m in masks)/len(masks) for c in columns}
    jaccard=[]; kuncheva=[]; p=len(columns)
    for a,b in combinations(masks,2):
        r=len(a&b); jaccard.append(r/len(a|b)); k=len(a)
        if k==len(b) and 0<k<p: kuncheva.append((r*p-k*k)/(k*(p-k)))
    return {'frequency':frequency,'jaccard':float(np.mean(jaccard)),
            'kuncheva':float(np.mean(kuncheva)) if len(kuncheva)==len(jaccard) else None,
            'consensus':[c for c in columns if frequency[c]>=consensus], 'resamples':len(masks)}


def resample_stability(rows, columns, target, selector, folds, *, consensus=.8):
    x=np.asarray(rows); y=np.asarray(target)
    if len(x)!=len(y): raise ValueError('Target length mismatch')
    selections=[]
    for fold in folds:
        idx=np.asarray(fold)
        if idx.ndim!=1 or idx.dtype.kind not in 'iu' or len(idx)<2 or np.any(idx<0) or np.any(idx>=len(x)):
            raise ValueError('Invalid training resample')
        selections.append(selector(x[idx],columns,y[idx]).names)
    return selection_stability(columns,selections,consensus=consensus)
