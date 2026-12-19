"""Deterministic chained regression imputation; numeric features only, no target.
Fit on training rows; replay learned equations without refitting. Not multiple imputation.
"""
import numpy as np


def _matrix(rows):
    a=np.asarray(rows,dtype=float)
    if a.ndim!=2 or not 2<=a.shape[1]<=32 or not 1<=len(a)<=10000 or np.isinf(a).any():
        raise ValueError('Invalid numeric matrix or budget')
    return a.copy()


def fit_iterative(rows, *, max_iter=10, tolerance=1e-5, ridge=1.0):
    a=_matrix(rows)
    if type(max_iter) is not int or not 1<=max_iter<=20 or not np.isfinite(tolerance) or tolerance<=0 or not np.isfinite(ridge) or ridge<=0:
        raise ValueError('Invalid iterative parameters')
    mask=np.isnan(a)
    if np.any((~mask).sum(axis=0)<2):raise ValueError('Each feature needs two observed training values')
    center=np.nanmedian(a,axis=0); scale=np.nanstd(a,axis=0); scale[scale==0]=1
    z=(a-center)/scale; z[mask]=0
    equations=[]; converged=False
    for _ in range(max_iter):
        old=z.copy()
        for j in range(z.shape[1]):
            ix=[k for k in range(z.shape[1]) if k!=j]; obs=~mask[:,j]
            x=z[obs][:,ix]; y=z[obs,j]; xm=x.mean(axis=0); ym=y.mean(); xc=x-xm
            beta=np.linalg.solve(xc.T@xc+ridge*np.eye(len(ix)),xc.T@(y-ym)); intercept=ym-xm@beta
            z[mask[:,j],j]=z[mask[:,j]][:,ix]@beta+intercept
            equations.append({'column':j,'coef':beta.tolist(),'intercept':float(intercept)})
        if not np.isfinite(z).all():raise ValueError('Nonfinite iterative result')
        if np.max(np.abs(z-old))<=tolerance:converged=True;break
    model={'center':center.tolist(),'scale':scale.tolist(),'equations':equations,'converged':converged,'iterations':len(equations)//a.shape[1]}
    return model


def transform_iterative(rows, model):
    a=_matrix(rows); n=a.shape[1]; mask=np.isnan(a)
    center=np.asarray(model['center'],dtype=float); scale=np.asarray(model['scale'],dtype=float); eq=model['equations']
    if center.shape!=(n,) or scale.shape!=(n,) or not np.isfinite(center).all() or not np.isfinite(scale).all() or np.any(scale<=0) or not n<=len(eq)<=20*n or len(eq)%n:
        raise ValueError('Invalid fitted iterative model')
    z=(a-center)/scale; z[mask]=0
    for i,e in enumerate(eq):
        j=e['column']; beta=np.asarray(e['coef'],dtype=float); intercept=float(e['intercept'])
        if type(j) is not int or j!=i%n or beta.shape!=(n-1,) or not np.isfinite(beta).all() or not np.isfinite(intercept):raise ValueError('Invalid fitted equation')
        ix=[k for k in range(n) if k!=j]; z[mask[:,j],j]=z[mask[:,j]][:,ix]@beta+intercept
    a[mask]=(z*scale+center)[mask]
    if not np.isfinite(a).all():raise ValueError('Nonfinite iterative result')
    return a


def numeric_rows(rows, indices):
    """Blank cells are missing; reject nonnumeric observed values."""
    return [[float(row[j]) if row[j].strip() else float('nan') for j in indices] for row in rows]


def apply_iterative(rows, indices, model, fmt):
    if not rows:
        return 0
    values=transform_iterative(numeric_rows(rows, indices),model)
    changed=0
    for row, result in zip(rows,values):
        for j,v in zip(indices,result):
            if not row[j].strip():
                row[j]=fmt(v); changed+=1
    return changed
