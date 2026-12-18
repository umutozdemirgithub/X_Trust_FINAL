"""Read-only descriptive statistics; finite observations only."""
import math
import statistics as st
from collections import Counter


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def describe(rows, column):
    raw = [r[column] for r in rows]
    xs = sorted(x for v in raw if (x := number(v)) is not None)
    n = len(xs)
    result = dict(total=len(raw), missing=sum(not v.strip() for v in raw), finite=n, distinct=len(set(raw)), invalid=sum(bool(v.strip()) and number(v) is None for v in raw))
    if not n:
        return result
    def quantile(p):
        i = (n-1)*p
        j = int(i)
        return xs[j] + (xs[min(j+1,n-1)]-xs[j])*(i-j)
    mean = st.mean(xs)
    q1, q3 = quantile(.25), quantile(.75)
    sd = st.stdev(xs) if n > 1 else None
    iqr = q3-q1
    result.update(mean=mean, median=quantile(.5), minimum=xs[0], maximum=xs[-1], q1=q1, q3=q3, iqr=iqr, variance=st.variance(xs) if n>1 else None, std=sd, iqr_outliers=sum(x<q1-1.5*iqr or x>q3+1.5*iqr for x in xs), z_outliers=sum(abs(x-mean)/sd>3 for x in xs) if sd else 0)
    counts = Counter(xs)
    peak = max(counts.values())
    result['modes'] = [x for x,c in counts.items() if c==peak][:20] if peak>1 else []
    if sd:
        z = [(x-mean)/sd for x in xs]
        result['skewness'] = n/((n-1)*(n-2))*sum(v**3 for v in z) if n>2 else None
        result['excess_kurtosis'] = n*(n+1)/((n-1)*(n-2)*(n-3))*sum(v**4 for v in z)-3*(n-1)**2/((n-2)*(n-3)) if n>3 else None
    return result


def ranks(xs):
    order = sorted(range(len(xs)), key=xs.__getitem__)
    out = [0.0]*len(xs)
    i=0
    while i<len(xs):
        j=i+1
        while j<len(xs) and xs[order[j]]==xs[order[i]]: j+=1
        for k in order[i:j]: out[k]=(i+j+1)/2
        i=j
    return out


def correlation(rows, a, b):
    pairs=[(x,y) for r in rows if (x:=number(r[a])) is not None and (y:=number(r[b])) is not None]
    if len(pairs)<2: return dict(n=len(pairs), pearson=None, spearman=None)
    x,y=map(list,zip(*pairs))
    def corr(u,v):
        try: return st.correlation(u,v)
        except st.StatisticsError: return None
    return dict(n=len(x), pearson=corr(x,y), spearman=corr(ranks(x),ranks(y)))
