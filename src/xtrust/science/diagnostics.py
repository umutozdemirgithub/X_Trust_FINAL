"""Read-only exploratory diagnostics; no fitted preprocessing or causal claims."""
from collections import Counter
import math
import numpy as np
from scipy import stats
from xtrust.science.statistics import number


def quality(rows, columns):
    n = len(rows)
    if any(len(r) != len(columns) for r in rows):
        raise ValueError('Ragged dataset')
    patterns = Counter(tuple(i for i, v in enumerate(r) if not str(v).strip()) for r in rows)
    summaries = []
    for i, name in enumerate(columns):
        values = [str(r[i]).strip() for r in rows]
        observed = [v for v in values if v]
        counts = Counter(observed)
        finite = sum(number(v) is not None for v in observed)
        infinite = sum(v.lower() in {'inf','+inf','-inf','infinity','+infinity','-infinity'} for v in observed)
        dominance = max(counts.values(), default=0) / len(observed) if observed else None
        summaries.append(dict(column=name, missing=n-len(observed), missing_rate=(n-len(observed))/n if n else None,
                              distinct=len(counts), finite=finite, infinite=infinite,
                              non_numeric=len(observed)-finite-infinite,
                              constant=len(counts)==1, quasi_constant=dominance is not None and dominance>=.99,
                              high_cardinality=len(counts)>=50 and len(counts)/len(observed)>=.9,
                              top_values=counts.most_common(10)))
    return dict(rows=n, columns=len(columns), duplicate_rows=n-len(set(map(tuple,rows))),
                rows_with_missing=sum(c for p,c in patterns.items() if p),
                missing_patterns=[dict(columns=list(p),count=c) for p,c in patterns.most_common(20)],
                distinct_missing_patterns=len(patterns), column_quality=summaries,
                missingness_caveat='Observed patterns alone cannot establish MCAR, MAR or MNAR.')


def numeric_diagnostics(rows, a, b):
    xs=np.array([x for r in rows if (x:=number(r[a])) is not None], dtype=float)
    pairs=[(x,y) for r in rows if (x:=number(r[a])) is not None and (y:=number(r[b])) is not None]
    result=dict(n=len(xs), mad=None, modified_z_outliers=None, shapiro=None, kendall=None)
    if len(xs):
        med=float(np.median(xs)); mad=float(np.median(np.abs(xs-med)))
        result.update(mad=mad, modified_z_outliers=int(np.sum(np.abs(.67448975*(xs-med)/mad)>3.5)) if mad>0 else None)
    if 3<=len(xs)<=5000 and np.ptp(xs)>0:
        w,p=stats.shapiro(xs)
        result['shapiro']=dict(statistic=float(w),p_value=float(p))
    if len(pairs)>=2:
        x,y=zip(*pairs)
        if len(set(x))>1 and len(set(y))>1:
            t,p=stats.kendalltau(x,y)
            if math.isfinite(t) and math.isfinite(p): result['kendall']=dict(tau=float(t),p_value=float(p),n=len(pairs))
    result['interpretation']='Exploratory, unadjusted p-values; independence assumptions must be assessed. Shapiro limited to 3–5000 nonconstant observations; zero MAD leaves modified Z undefined.'
    return result
