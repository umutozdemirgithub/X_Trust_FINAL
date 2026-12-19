"""Explicit, immutable training-fitted clipping; never removes observations."""
from dataclasses import dataclass, asdict
import math
from xtrust.science.statistics import number
from xtrust.science.outlier_detection import fit_outlier_rule


@dataclass(frozen=True)
class ClippingRule:
    method: str
    lower: float
    upper: float
    n_finite: int
    parameters: tuple

    def transform(self, values):
        return tuple(v if (x := number(v)) is None or self.lower <= x <= self.upper
                     else min(self.upper, max(self.lower, x)) for v in values)

    def provenance(self):
        return {**asdict(self), 'fit_scope': 'train_only', 'row_removal': False}


def fit_clipping(training_values, method, *, lower_quantile=.01, upper_quantile=.99, threshold=None):
    xs = sorted(x for v in training_values if (x := number(v)) is not None)
    if len(xs) < 4:
        raise ValueError('Insufficient finite training observations')
    if method == 'winsorize':
        if threshold is not None or not 0 <= lower_quantile < upper_quantile <= 1:
            raise ValueError('Invalid quantile configuration')
        def quantile(p):
            i = p*(len(xs)-1)
            j = int(i)
            f = i-j
            return (1-f)*xs[j]+f*xs[min(j+1,len(xs)-1)]
        lo, hi = quantile(lower_quantile), quantile(upper_quantile)
        params = (lower_quantile, upper_quantile)
    else:
        methods = {'clip_iqr':'iqr', 'clip_zscore':'zscore', 'clip_mad':'modified_zscore'}
        if method not in methods:
            raise ValueError('Unknown clipping method')
        rule = fit_outlier_rule(xs, methods[method], threshold)
        if rule.status != 'ready':
            raise ValueError(rule.status)
        lo, hi = rule.lower, rule.upper
        params = (rule.threshold,)
    if not math.isfinite(lo) or not math.isfinite(hi) or lo >= hi:
        raise ValueError('Degenerate clipping bounds')
    return ClippingRule(method, lo, hi, len(xs), params)
