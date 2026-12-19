"""Frozen training-only empirical midrank quantile mapping."""
from dataclasses import dataclass, asdict
import numpy as np
from scipy.special import ndtr, ndtri
from xtrust.science.statistics import number

@dataclass(frozen=True)
class QuantileTransform:
    method: str
    knots: tuple
    probabilities: tuple
    n_finite: int

    def transform(self, values):
        result = []
        for v in values:
            x = number(v)
            if x is None:
                result.append(v)
                continue
            p = np.interp(x, self.knots, self.probabilities)
            result.append(float(ndtri(p) if self.method == 'gaussian' else p))
        return tuple(result)

    def inverse_transform(self, values):
        result = []
        for v in values:
            x = number(v)
            if x is None:
                result.append(v)
                continue
            if self.method == 'uniform' and not 0 <= x <= 1:
                raise ValueError('Uniform probability outside [0,1]')
            p = ndtr(x) if self.method == 'gaussian' else x
            result.append(float(np.interp(p, self.probabilities, self.knots)))
        return tuple(result)

    def provenance(self):
        return {**asdict(self), 'fit_scope': 'train_only', 'ties': 'midrank', 'outside_range': 'saturate', 'inverse_exact_outside_range': False}


def fit_quantile_transform(training_values, method='uniform'):
    if method not in ('uniform', 'gaussian'):
        raise ValueError('Unknown quantile transformation')
    xs = np.array([x for v in training_values if (x := number(v)) is not None], dtype=float)
    if len(xs) < 3:
        raise ValueError('At least three finite training observations required')
    knots, counts = np.unique(xs, return_counts=True)
    if len(knots) < 2:
        raise ValueError('Constant training data')
    if len(knots) > 100000:
        raise ValueError('Too many unique quantile knots')
    probs = (np.cumsum(counts) - counts / 2) / len(xs)
    return QuantileTransform(method, tuple(map(float, knots)), tuple(map(float, probs)), len(xs))
