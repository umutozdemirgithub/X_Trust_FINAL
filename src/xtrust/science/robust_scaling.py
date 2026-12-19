"""Immutable training-fitted robust affine transformations."""
from dataclasses import dataclass, asdict
import math
import numpy as np
from xtrust.science.statistics import number

@dataclass(frozen=True)
class RobustScale:
    method: str
    center: float
    scale: float
    n_finite: int
    quantile_range: tuple | None

    def _apply(self, values, inverse):
        result = []
        for v in values:
            x = number(v)
            if x is None:
                result.append(v)
                continue
            y = x*self.scale+self.center if inverse else (x-self.center)/self.scale
            if not math.isfinite(y):
                raise ValueError('Nonfinite transformation result')
            result.append(y)
        return tuple(result)

    def transform(self, values):
        return self._apply(values, False)

    def inverse_transform(self, values):
        return self._apply(values, True)

    def provenance(self):
        return {**asdict(self), 'fit_scope': 'train_only', 'row_removal': False}


def fit_robust_scale(training_values, method='iqr', *, quantile_range=None):
    xs = np.array([x for v in training_values if (x := number(v)) is not None])
    if len(xs) < 4:
        raise ValueError('Insufficient finite training observations')
    center = float(np.median(xs))
    if method == 'iqr':
        q = (.25, .75) if quantile_range is None else tuple(quantile_range)
        if len(q) != 2 or not 0 <= q[0] < q[1] <= 1:
            raise ValueError('Invalid quantile range')
        lo, hi = np.quantile(xs, q)
        scale = float(hi-lo)
    elif method == 'mad':
        if quantile_range is not None:
            raise ValueError('MAD does not accept quantile range')
        q = None
        scale = float(np.median(np.abs(xs-center))) * 1.482602218505602
    else:
        raise ValueError('Unknown robust scaling method')
    if not math.isfinite(center) or not math.isfinite(scale) or scale <= 0:
        raise ValueError('Degenerate robust scale')
    return RobustScale(method, center, scale, len(xs), q)
