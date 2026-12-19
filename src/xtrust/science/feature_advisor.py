"""Read-only feature selection summaries, never modifies a pipeline."""
from .feature_filter import _matrix
import numpy as np


def feature_advisor(rows, columns, *, mode='smart_guided'):
    if mode not in ('automatic','smart_guided','expert'): raise ValueError('Invalid mode')
    x=_matrix(rows,columns)
    if len(x)<2: raise ValueError('Insufficient rows')
    variances=np.var(x,axis=0)
    if not np.isfinite(variances).all(): raise ValueError('Variance overflow')
    constant=[c for c,v in zip(columns,variances) if v==0]
    suggestions=[] if mode=='expert' else ([{'method':'variance','reason':'constant features'}] if constant else [])
    return {'scope':'training_only','review_only':True,'mode':mode,'constant':constant,'suggestions':suggestions,
            'graphics':{'variance':[{'feature':c,'value':float(v)} for c,v in zip(columns,variances)]}}
