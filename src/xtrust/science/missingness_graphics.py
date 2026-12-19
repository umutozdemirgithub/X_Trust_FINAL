"""Training-only paired chart data; no rendering or fitting side effects."""
from collections import Counter
import numpy as np
from xtrust.science.statistics import number


def paired_graphics(before, after, columns, output_columns, features):
    raw, out = dict(before), dict(after)
    if len(raw)!=len(before) or len(out)!=len(after) or not set(out)<=set(raw):
        raise ValueError('Invalid observation identities')
    if len(raw)>50000 or len(columns)>512 or len(set(columns))!=len(columns) or len(set(output_columns))!=len(output_columns):
        raise ValueError('Invalid chart dimensions')
    ids=list(out)
    result=[]
    for j in features[:32]:
        name=columns[j]
        if name not in output_columns: continue
        k=output_columns.index(name)
        a=[raw[i][j] for i in ids]; b=[out[i][k] for i in ids]
        ma=[not str(v).strip() for v in a]; mb=[not str(v).strip() for v in b]
        d=dict(column=name,before_missing=sum(ma),after_missing=sum(mb),filled=sum(x and not y for x,y in zip(ma,mb)))
        x=[n for v in a if (n:=number(v)) is not None]; y=[n for v in b if (n:=number(v)) is not None]
        if x and y and len(x)==len(a)-sum(ma) and len(y)==len(b)-sum(mb):
            lo,hi=min(x+y),max(x+y)
            if np.isfinite(hi-lo):
                edges=np.linspace(lo,hi,17) if hi>lo else np.array([lo,hi])
                d['histogram']=dict(edges=edges.tolist(),before=np.histogram(x,edges)[0].tolist(),after=np.histogram(y,edges)[0].tolist())
                d['quantiles']={'before':np.quantile(x,[0,.25,.5,.75,1]).tolist(),'after':np.quantile(y,[0,.25,.5,.75,1]).tolist()}
            d.update(distribution_details(x,y))
        result.append(d)
    selected=[columns[j] for j in features[:32] if columns[j] in output_columns]
    patterns=Counter(tuple(name for name in selected if not str(raw[i][columns.index(name)]).strip()) for i in ids)
    return dict(correlations=correlation_details(raw,out,ids,columns,output_columns,selected),scope='train_only',paired_rows=len(ids),removed_rows=len(raw)-len(out),columns=result,patterns=[dict(columns=list(k),count=v) for k,v in patterns.most_common(20)],matrix=dict(columns=selected,before=[[int(not str(raw[i][columns.index(n)]).strip()) for n in selected] for i in ids[:200]],after=[[int(not str(out[i][output_columns.index(n)]).strip()) for n in selected] for i in ids[:200]],sample_rows=min(200,len(ids))))


def distribution_details(x, y):
    """Common-grid KDE and sample variance; undefined values remain null."""
    from scipy.stats import gaussian_kde
    x,y=np.asarray(x,float),np.asarray(y,float)
    def variance(a):
        v=float(np.var(a,ddof=1)) if len(a)>1 else None
        return v if v is not None and np.isfinite(v) else None
    vx,vy=variance(x),variance(y)
    result={'before_variance':vx,'after_variance':vy,'variance_ratio':None,'kde':None}
    if vx and vy is not None and np.isfinite(vy/vx): result['variance_ratio']=vy/vx
    if vx and vy and len(x)>1 and len(y)>1:
        grid=np.linspace(min(x.min(),y.min()),max(x.max(),y.max()),64)
        try:
            a,b=gaussian_kde(x)(grid),gaussian_kde(y)(grid)
            if np.isfinite(a).all() and np.isfinite(b).all(): result['kde']={'grid':grid.tolist(),'before':a.tolist(),'after':b.tolist()}
        except (ValueError,np.linalg.LinAlgError): pass
    return result


def correlation_details(raw,out,ids,columns,output_columns,selected):
    def corr(a,b):
        pairs=[(x,y) for v,w in zip(a,b) if (x:=number(v)) is not None and (y:=number(w)) is not None]
        if len(pairs)<3: return None,len(pairs)
        x,y=np.asarray(pairs).T
        if np.ptp(x)==0 or np.ptp(y)==0: return None,len(pairs)
        r=float(np.corrcoef(x,y)[0,1]); return (r if np.isfinite(r) else None),len(pairs)
    result=[]
    for i,n in enumerate(selected):
        for k in selected[i+1:]:
            a,na=corr([raw[r][columns.index(n)] for r in ids],[raw[r][columns.index(k)] for r in ids])
            b,nb=corr([out[r][output_columns.index(n)] for r in ids],[out[r][output_columns.index(k)] for r in ids])
            result.append(dict(x=n,y=k,before=a,after=b,before_n=na,after_n=nb,delta=b-a if a is not None and b is not None else None))
    return result


def imputation_uncertainty(original, completed):
    """Descriptive between-chain cell uncertainty, not Rubin pooled inference."""
    a=np.asarray(original,float); b=np.asarray(completed,float)
    if a.ndim!=2 or b.ndim!=3 or b.shape[1:]!=a.shape or not 2<=len(b)<=20 or a.size>320000 or np.isinf(a).any() or not np.isfinite(b).all():
        raise ValueError('Invalid imputation uncertainty inputs')
    mask=np.isnan(a)
    if not np.all(b[:,~mask]==a[~mask]): raise ValueError('Observed values changed')
    result=[]
    for j in range(a.shape[1]):
        v=b[:,mask[:,j],j]
        sd=np.std(v,axis=0,ddof=1)
        if not np.isfinite(sd).all(): raise ValueError('Nonfinite uncertainty')
        result.append(dict(column=j,missing_cells=int(mask[:,j].sum()),mean_between_chain_sd=float(sd.mean()) if sd.size else None,cell_sd=sd[:200].tolist()))
    return dict(chains=len(b),columns=result,kind='descriptive_between_chain_sd')
