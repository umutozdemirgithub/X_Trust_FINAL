"""Descriptive paired fold summaries; overlapping CV folds are not independent."""
import math
from itertools import combinations
import numpy as np


def describe(result, lower):
    distributions = {}
    paired = {}
    for metric in result['metrics']:
        series = []
        for exp in result['experiments']:
            values = [f.get(metric) if metric in ('fit_ms','predict_ms') else f['metrics'].get(metric) for f in exp['folds']]
            values = [float(v) if v is not None and math.isfinite(v) else None for v in values]
            finite = [v for v in values if v is not None]
            q = np.percentile(finite, [0,25,50,75,100]).tolist() if finite else None
            series.append({'model':exp['model_label'],'values':values,'five_number':q,'n':len(finite)})
        distributions[metric] = series
        pairs = []
        for a,b in combinations(series,2):
            delta = [(y-x if metric in lower else x-y) for x,y in zip(a['values'],b['values']) if x is not None and y is not None]
            pairs.append({'a':a['model'],'b':b['model'],'n':len(delta),'mean_advantage_a':float(np.mean(delta)) if delta else None,'wins_a':sum(d>0 for d in delta),'ties':sum(d==0 for d in delta),'wins_b':sum(d<0 for d in delta)})
        paired[metric] = pairs
    return {'distributions':distributions,'paired':paired,'interpretation':'Descriptive only: overlapping CV folds are dependent; no significance claim.'}


def radar_scores(result, lower):
    """Relative min-max scores; ties are neutral and missing stays missing."""
    rows = result['rows']
    scores = [{'model': r['model'], 'scores': []} for r in rows]
    for metric in result['metrics']:
        vals = [r['values'].get(metric) for r in rows]
        finite = [v for v in vals if v is not None and math.isfinite(v)]
        for row, v in zip(scores, vals):
            score = None
            if v is not None and math.isfinite(v):
                lo, hi = min(finite), max(finite)
                score = 0.5 if lo == hi else ((hi-v) if metric in lower else (v-lo))/(hi-lo)
            row['scores'].append(score)
    return scores
