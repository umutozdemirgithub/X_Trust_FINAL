"""Frozen, training-fitted affine scaling for numeric features."""
from dataclasses import dataclass, asdict
import math
import numpy as np
from xtrust.science.statistics import number

@dataclass(frozen=True)
class AffineScale:
    method: str
    center: float
    scale: float
    offset: float
    n_finite: int
    feature_range: tuple | None

    def _apply(self, values, inverse=False):
        result = []
        for v in values:
            x = number(v)
            if x is None:
                result.append(v)
                continue
            y = (x-self.offset)*self.scale+self.center if inverse else (x-self.center)/self.scale+self.offset
            if not math.isfinite(y):
                raise ValueError('Nonfinite transformation result')
            result.append(y)
        return tuple(result)

    def transform(self, values):
        return self._apply(values)

    def inverse_transform(self, values):
        return self._apply(values, True)

    def provenance(self):
        return {**asdict(self), 'fit_scope': 'train_only', 'clip': False}


def fit_affine_scale(training_values, method='standard', *, feature_range=None):
    xs = np.array([x for v in training_values if (x := number(v)) is not None], dtype=float)
    if len(xs) < 2:
        raise ValueError('Insufficient finite training observations')
    if method != 'minmax' and feature_range is not None:
        raise ValueError('Feature range is only supported for minmax')
    offset, bounds = 0., None
    if method == 'standard':
        center, scale = float(np.mean(xs)), float(np.std(xs))
    elif method == 'minmax':
        bounds = (0., 1.) if feature_range is None else tuple(map(float, feature_range))
        if len(bounds) != 2 or not all(map(math.isfinite, bounds)) or not bounds[0] < bounds[1]:
            raise ValueError('Invalid feature range')
        center, offset = float(np.min(xs)), bounds[0]
        scale = (float(np.max(xs))-center)/(bounds[1]-bounds[0])
    elif method == 'maxabs':
        center, scale = 0., float(np.max(np.abs(xs)))
    else:
        raise ValueError('Unknown scaling method')
    if not math.isfinite(center) or not math.isfinite(scale) or scale <= 0:
        raise ValueError('Degenerate scale')
    return AffineScale(method, center, scale, offset, len(xs), bounds)
