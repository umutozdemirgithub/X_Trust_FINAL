"""Exploratory missingness associations, not identification of missingness mechanisms."""
from collections import Counter
import numpy as np
from scipy.stats import fisher_exact, mannwhitneyu
from xtrust.science.statistics import number


def missingness(rows, columns, a, b):
    if not rows or len(rows)>50000 or len(columns)>512 or any(len(r)!=len(columns) for r in rows):
        raise ValueError('Invalid missingness analysis dimensions')
    if a==b or not all(type(i) is int and 0<=i<len(columns) for i in (a,b)):
        raise ValueError('Select two distinct columns')
    mask=np.array([[not str(v).strip() for v in r] for r in rows], dtype=bool)
    patterns=Counter(tuple(np.flatnonzero(r).tolist()) for r in mask)
    table=[[int(np.sum((mask[:,a]==i)&(mask[:,b]==j))) for j in (False,True)] for i in (False,True)]
    indicator_p=None
    if all(sum(r)>0 for r in table) and all(sum(r[j] for r in table)>0 for j in range(2)):
        indicator_p=float(fisher_exact(table).pvalue)
    groups=[[],[]]
    for r, missing in zip(rows,mask[:,a]):
        v=number(r[b])
        if v is not None: groups[int(missing)].append(v)
    observed_test=None
    if min(map(len,groups))>=5:
        u,p=mannwhitneyu(*groups,alternative='two-sided',method='asymptotic')
        observed_test=dict(u=float(u),p_value=float(p),rank_biserial=float(2*u/(len(groups[0])*len(groups[1]))-1))
    return dict(rows=len(rows), columns=list(columns), missing_counts=mask.sum(axis=0).tolist(), patterns=[dict(columns=[columns[i] for i in k],count=v) for k,v in patterns.most_common(20)], distinct_patterns=len(patterns), selected=[columns[a],columns[b]], indicator_table=table, indicator_p_value=indicator_p, observed_group_sizes=list(map(len,groups)), observed_test=observed_test, mechanism='not_identified', caveat='Exploratory unadjusted tests assume independent rows. Associations do not establish MAR or MNAR; non-significance does not establish MCAR. Observed-value comparison excludes missing/non-numeric predictor values.')
