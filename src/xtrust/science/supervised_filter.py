"""Supervised feature ranking; callers must supply training partition only."""
from dataclasses import dataclass
import numpy as np
from sklearn.feature_selection import f_classif, f_regression, chi2, mutual_info_classif, mutual_info_regression
from .feature_filter import _matrix

@dataclass(frozen=True)
class SupervisedMask:
    columns: tuple
    indices: tuple
    scores: tuple
    method: str

    @property
    def names(self):
        return tuple(self.columns[i] for i in self.indices)

    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        return _matrix(rows, self.columns)[:, self.indices]


def fit_supervised_filter(rows, columns, target, *, method='anova', k=1, seed=42):
    columns = tuple(columns)
    if not columns or len(set(columns)) != len(columns) or any(not isinstance(c,str) or not c for c in columns):
        raise ValueError('Unique feature names required')
    if type(k) is not int or not 1 <= k <= len(columns):
        raise ValueError('Invalid feature count')
    x = _matrix(rows, columns)
    y = np.asarray(target, dtype=float)
    if len(x) < 5 or len(columns)>4096 or y.shape != (len(x),) or not np.isfinite(y).all() or len(np.unique(y)) < 2:
        raise ValueError('Invalid training data or target')
    if method in ('anova','chi2','mi_classification'):
        _, counts = np.unique(y, return_counts=True)
        if not np.equal(y, np.floor(y)).all() or min(counts)<2:
            raise ValueError('Integer class labels with at least two observations per class required')
    if method == 'chi2' and (x<0).any():
        raise ValueError('Chi-square requires nonnegative features')
    active = np.flatnonzero(np.any(x != x[0], axis=0))
    if len(active)<k:
        raise ValueError('Insufficient nonconstant features')
    z = x[:,active]
    if method == 'anova': scores = f_classif(z,y)[0]
    elif method == 'f_regression': scores = f_regression(z,y)[0]
    elif method == 'chi2': scores = chi2(z,y)[0]
    elif method == 'mi_classification': scores = mutual_info_classif(z,y,random_state=seed,n_neighbors=2)
    elif method == 'mi_regression': scores = mutual_info_regression(z,y,random_state=seed,n_neighbors=2)
    else: raise ValueError('Unknown supervised method')
    scores = np.asarray(scores)
    if np.isnan(scores).any() or (scores<0).any():
        raise ValueError('Invalid feature scores')
    scores = np.minimum(scores,np.finfo(float).max)
    ranked = sorted(zip(active,scores),key=lambda p:(-p[1],p[0]))
    return SupervisedMask(columns,tuple(sorted(int(i) for i,s in ranked[:k])),tuple((columns[i],float(s)) for i,s in ranked),method)
