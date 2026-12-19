"""Immutable training-fitted univariate outlier rules; detection never edits rows."""
from dataclasses import dataclass
import math
import statistics
from xtrust.science.statistics import number


@dataclass(frozen=True)
class OutlierRule:
    method: str
    threshold: float
    n_finite: int
    lower: float | None
    upper: float | None
    status: str

    def detect(self, values):
        """Return True/False for assessable values, None otherwise."""
        return tuple(None if (x := number(v)) is None or self.status != 'ready'
                     else x < self.lower or x > self.upper for v in values)


def fit_outlier_rule(training_values, method, threshold=None):
    defaults = {'iqr': 1.5, 'zscore': 3.0, 'modified_zscore': 3.5}
    if method not in defaults:
        raise ValueError('Unknown outlier method')
    k = defaults[method] if threshold is None else float(threshold)
    if not math.isfinite(k) or k <= 0:
        raise ValueError('Threshold must be finite and positive')
    xs = sorted(x for v in training_values if (x := number(v)) is not None)
    n = len(xs)
    if n < 4:
        return OutlierRule(method, k, n, None, None, 'insufficient_data')
    if method == 'iqr':
        def q(p):
            i = (n-1)*p
            j = int(i)
            return xs[j]+(xs[min(j+1,n-1)]-xs[j])*(i-j)
        a,b = q(.25),q(.75)
        spread = b-a
    elif method == 'zscore':
        a = b = statistics.mean(xs)
        spread = statistics.stdev(xs)
    else:
        a = b = statistics.median(xs)
        spread = statistics.median(abs(x-a) for x in xs)/.6744897501960817
    if spread == 0:
        return OutlierRule(method,k,n,None,None,'zero_dispersion')
    lo,hi = a-k*spread,b+k*spread
    if not all(map(math.isfinite,(lo,hi))):
        return OutlierRule(method,k,n,None,None,'nonfinite_bounds')
    return OutlierRule(method,k,n,lo,hi,'ready')
