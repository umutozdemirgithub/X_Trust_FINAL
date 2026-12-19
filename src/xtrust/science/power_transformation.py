"""Training-fitted power transforms, with explicit inverse domain checks."""
from dataclasses import dataclass, asdict
import math
import numpy as np
from scipy import stats, special
from xtrust.science.statistics import number

@dataclass(frozen=True)
class PowerTransform:
    method: str
    lmbda: float
    n_finite: int
    optimized: bool

    def _apply(self, values, inverse=False):
        result = []
        for v in values:
            x = number(v)
            if x is None:
                result.append(v)
                continue
            l = self.lmbda
            with np.errstate(all='ignore'):
                if self.method == 'boxcox':
                    if not inverse and x <= 0:
                        raise ValueError('Box-Cox requires positive values')
                    y = special.inv_boxcox(x, l) if inverse else special.boxcox(x, l)
                elif inverse:
                    y = special.inv_boxcox(x, l)-1 if x >= 0 else 1-special.inv_boxcox(-x, 2-l)
                else:
                    y = special.boxcox1p(x, l) if x >= 0 else -special.boxcox1p(-x, 2-l)
            if not math.isfinite(y) or (self.method == 'boxcox' and inverse and y <= 0):
                raise ValueError('Power transformation outside finite domain')
            result.append(float(y))
        return tuple(result)

    def transform(self, values):
        return self._apply(values)

    def inverse_transform(self, values):
        return self._apply(values, True)

    def provenance(self):
        return {**asdict(self), 'fit_scope': 'train_only', 'standardized': False}


def fit_power_transform(training_values, method='yeojohnson', *, lmbda=None):
    if method not in ('boxcox', 'yeojohnson'):
        raise ValueError('Unknown power transformation')
    xs = np.array([x for v in training_values if (x := number(v)) is not None], dtype=float)
    if len(xs) < 3 or np.min(xs) == np.max(xs):
        raise ValueError('Insufficient nonconstant training observations')
    if method == 'boxcox' and np.any(xs <= 0):
        raise ValueError('Box-Cox requires positive values')
    optimized = lmbda is None
    if optimized:
        _, lmbda = (stats.boxcox(xs) if method == 'boxcox' else stats.yeojohnson(xs))
    lmbda = float(lmbda)
    if not math.isfinite(lmbda):
        raise ValueError('Invalid lambda')
    fitted = PowerTransform(method, lmbda, len(xs), optimized)
    fitted.transform(xs)
    return fitted
