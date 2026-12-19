"""Frozen numeric polynomial feature schema; no target-dependent fitting."""
from dataclasses import dataclass
from itertools import combinations, combinations_with_replacement
from math import comb
import numpy as np

@dataclass(frozen=True)
class PolynomialSchema:
    columns: tuple[str, ...]
    terms: tuple[tuple[int, ...], ...]

    @property
    def names(self):
        return tuple('poly:' + '*'.join(str(i) for i in term) for term in self.terms)

    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        x = np.asarray(rows, dtype=float)
        if x.ndim != 2 or x.shape[1] != len(self.columns) or not np.isfinite(x).all():
            raise ValueError('Finite numeric feature matrix required')
        with np.errstate(over='ignore', invalid='ignore'):
            result = np.column_stack([np.prod(x[:, term], axis=1) for term in self.terms])
        if not np.isfinite(result).all():
            raise ValueError('Polynomial overflow')
        return result


def fit_polynomial(columns, *, degree=2, interaction_only=False, max_features=1024):
    columns = tuple(columns)
    if not columns or any(not isinstance(c, str) or not c for c in columns) or len(set(columns)) != len(columns):
        raise ValueError('Unique feature names required')
    if type(degree) is not int or not 1 <= degree <= 4 or type(max_features) is not int or not 1 <= max_features <= 10000:
        raise ValueError('Invalid polynomial limits')
    n = len(columns)
    count = sum(comb(n, k) if interaction_only else comb(n+k-1, k) for k in range(1, degree+1))
    if count > max_features:
        raise ValueError('Polynomial feature budget exceeded')
    generator = combinations if interaction_only else combinations_with_replacement
    terms = tuple(t for k in range(1, degree+1) for t in generator(range(n), k))
    return PolynomialSchema(columns, terms)
