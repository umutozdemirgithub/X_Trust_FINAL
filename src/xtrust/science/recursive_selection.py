"""Training-only recursive selection with frozen inference schema."""
from dataclasses import dataclass
import numpy as np
from sklearn.feature_selection import RFE, RFECV
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.utils.multiclass import type_of_target
from .feature_filter import _matrix

@dataclass(frozen=True)
class RecursiveSelection:
    columns: tuple
    indices: tuple
    ranking: tuple
    curve: tuple
    @property
    def names(self):
        return tuple(self.columns[i] for i in self.indices)
    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        return _matrix(rows, self.columns)[:, self.indices]

def fit_recursive_selection(rows, columns, target, *, task='regression', method='rfe', k=1, folds=5, seed=42):
    columns=tuple(columns)
    if not columns or len(columns)>256 or len(set(columns))!=len(columns):
        raise ValueError('Invalid feature schema or budget')
    if type(k) is not int or not 1<=k<=len(columns):
        raise ValueError('Invalid feature count')
    if method not in ('rfe','rfecv') or task not in ('regression','classification'):
        raise ValueError('Unknown method or task')
    x=_matrix(rows,columns)
    y=np.asarray(target)
    if y.ndim!=1 or len(y)!=len(x) or len(y)<5:
        raise ValueError('Invalid training target')
    if task=='regression':
        y=y.astype(float)
        if not np.isfinite(y).all() or np.unique(y).size<2:
            raise ValueError('Invalid regression target')
        estimator=Ridge(alpha=1.0)
        scoring='neg_mean_squared_error'
    else:
        if type_of_target(y) not in ('binary','multiclass') or np.unique(y).size<2:
            raise ValueError('Invalid classification target')
        estimator=LogisticRegression(max_iter=2000,random_state=seed)
        scoring='balanced_accuracy'
    if method=='rfe':
        selector=RFE(estimator,n_features_to_select=k)
    else:
        if type(folds) is not int or not 2<=folds<=min(10,len(y)):
            raise ValueError('Invalid fold count')
        if task=='classification' and min(np.unique(y,return_counts=True)[1])<folds:
            raise ValueError('Insufficient class support')
        cv=(KFold if task=='regression' else StratifiedKFold)(n_splits=folds,shuffle=True,random_state=seed)
        selector=RFECV(estimator,min_features_to_select=k,cv=cv,scoring=scoring,n_jobs=1)
    selector.fit(x,y)
    curve=()
    if method=='rfecv':
        scores=selector.cv_results_
        curve=tuple((int(n),float(m),float(s)) for n,m,s in zip(range(k,len(columns)+1),scores['mean_test_score'],scores['std_test_score']))
    return RecursiveSelection(columns,tuple(map(int,np.flatnonzero(selector.support_))),tuple(map(int,selector.ranking_)),curve)
