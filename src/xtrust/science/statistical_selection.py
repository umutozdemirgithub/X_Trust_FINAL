"""Supervised feature ranking fitted exclusively on caller-supplied training rows."""
from dataclasses import dataclass
import warnings
import numpy as np
from sklearn.feature_selection import f_classif, f_regression, chi2, mutual_info_classif, mutual_info_regression
from .feature_filter import _matrix

@dataclass(frozen=True)
class StatisticalSelection:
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


def fit_statistical_selection(rows, columns, target, *, method='anova', k=1, seed=42):
    columns = tuple(columns)
    if not columns or len(columns)>4096 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns):
        raise ValueError('Unique feature names required')
    if type(k) is not int or not 1 <= k <= len(columns):
        raise ValueError('Invalid feature count')
    x = _matrix(rows, columns)
    y = np.asarray(target)
    if y.ndim != 1 or len(y)!=len(x) or len(x)<5:
        raise ValueError('Invalid training target')
    if method not in ('anova','chi2','f_regression','mi_classification','mi_regression'):
        raise ValueError('Unknown selection method')
    if method in ('f_regression','mi_regression'):
        y = y.astype(float)
        if not np.isfinite(y).all() or np.unique(y).size<2:
            raise ValueError('Finite nonconstant regression target required')
    else:
        from sklearn.utils.multiclass import type_of_target
        if type_of_target(y) not in ('binary','multiclass') or np.unique(y).size<2:
            raise ValueError('Classification target required')
        if method in ('anova','mi_classification') and np.min(np.unique(y,return_counts=True)[1])<2:
            raise ValueError('At least two samples per class required')
    if method=='chi2' and np.any(x<0):
        raise ValueError('Chi-square requires nonnegative features')
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='Features .* are constant')
        with np.errstate(divide='ignore',invalid='ignore'):
            if method=='anova': scores=f_classif(x,y)[0]
            elif method=='chi2': scores=chi2(x,y)[0]
            elif method=='f_regression': scores=f_regression(x,y)[0]
            elif method=='mi_classification': scores=mutual_info_classif(x,y,random_state=seed)
            else: scores=mutual_info_regression(x,y,random_state=seed)
    constant=np.all(x==x[0],axis=0)
    scores=np.asarray(scores,dtype=float)
    scores[constant]=0
    if np.isnan(scores).any() or np.isneginf(scores).any():
        raise ValueError('Undefined feature scores')
    scores=np.minimum(scores,np.finfo(float).max)
    eligible=[i for i in range(len(columns)) if not constant[i]]
    if len(eligible)<k: raise ValueError('Insufficient nonconstant features')
    selected=sorted(sorted(eligible,key=lambda i:(-scores[i],i))[:k])
    return StatisticalSelection(columns,tuple(selected),tuple(map(float,scores)),method)
