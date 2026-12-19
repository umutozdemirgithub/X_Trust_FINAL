"""Smoothed target encoding with explicit, disjoint cross-fitting folds."""
from dataclasses import dataclass
from collections import defaultdict
import math
from xtrust.science.categorical_encoding import _category

@dataclass(frozen=True)
class TargetEncoder:
    prior: float
    mapping: tuple
    smoothing: float
    task: str

    def transform(self, values):
        lookup = dict(self.mapping)
        return tuple(lookup.get(_category(v), self.prior) for v in values)

    def provenance(self):
        return {'prior': self.prior, 'mapping': [list(p) for p in self.mapping],
                'smoothing': self.smoothing, 'task': self.task, 'fit_scope': 'train_only'}


def fit_target(values, targets, *, smoothing=10., task='regression'):
    keys = tuple(map(_category, values))
    y = tuple(map(float, targets))
    smoothing = float(smoothing)
    if not keys or len(keys) != len(y) or not all(map(math.isfinite, y)):
        raise ValueError('Invalid aligned training data')
    if not math.isfinite(smoothing) or smoothing < 0 or task not in ('regression', 'binary'):
        raise ValueError('Invalid configuration')
    if task == 'binary' and any(v not in (0., 1.) for v in y):
        raise ValueError('Binary targets must be 0 or 1')
    groups = defaultdict(list)
    for k, v in zip(keys, y):
        groups[k].append(v)
    if len(groups) > 4096 or any(len(k)>256 for k in groups if k is not None):
        raise ValueError('Category limit exceeded')
    prior = math.fsum(y)/len(y)
    mapping = tuple((k, (math.fsum(groups[k])+smoothing*prior)/(len(groups[k])+smoothing))
                    for k in sorted(groups, key=lambda k:(k is not None,k or '')))
    if not all(math.isfinite(v) for _,v in mapping):
        raise ValueError('Nonfinite encoding')
    return TargetEncoder(prior, mapping, smoothing, task)


def cross_fit_target(values, targets, folds, **kwargs):
    """Require explicit disjoint train/validation indices and exact OOF coverage.

    Caller must supply group/time-safe folds when applicable. No holdout rows belong here.
    """
    x, y = tuple(values), tuple(targets)
    n = len(x)
    if n != len(y) or not n:
        raise ValueError('Invalid aligned data')
    out = [None]*n
    for train, val in folds:
        train, val = tuple(train), tuple(val)
        if (not train or not val or any(type(i) is not int or not 0 <= i < n for i in train+val)
            or len(set(train)) != len(train) or len(set(val)) != len(val)
            or set(train)&set(val) or any(out[i] is not None for i in val)):
            raise ValueError('Invalid or overlapping fold')
        fitted = fit_target([x[i] for i in train], [y[i] for i in train], **kwargs)
        for i, v in zip(val, fitted.transform(x[i] for i in val)):
            out[i] = v
    if any(v is None for v in out):
        raise ValueError('Incomplete OOF coverage')
    return tuple(out), fit_target(x, y, **kwargs)
