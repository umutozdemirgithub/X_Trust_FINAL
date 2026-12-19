"""Model-based feature selection with immutable inference mask."""
from dataclasses import dataclass
from sklearn import __version__ as sklearn_version
from packaging.version import Version
import numpy as np
from sklearn.linear_model import Lasso, ElasticNet, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, ExtraTreesRegressor, ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.utils.multiclass import type_of_target
from .feature_filter import _matrix

@dataclass(frozen=True)
class ModelSelectionMask:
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

def fit_model_selection(rows, columns, target, *, task='regression', method='lasso', k=1, alpha=0.01, seed=42):
    columns=tuple(columns)
    if not columns or len(columns)>1024 or len(set(columns))!=len(columns):
        raise ValueError('Invalid feature schema or budget')
    if type(k) is not int or not 1<=k<=len(columns):
        raise ValueError('Invalid feature count')
    if task not in ('regression','classification') or not np.isfinite(alpha) or alpha<=0:
        raise ValueError('Invalid task or regularization')
    x=_matrix(rows,columns)
    y=np.asarray(target)
    if y.ndim!=1 or len(y)!=len(x) or len(y)<5:
        raise ValueError('Invalid training target')
    if task=='regression':
        y=y.astype(float)
        if not np.isfinite(y).all() or np.unique(y).size<2:
            raise ValueError('Invalid regression target')
    elif type_of_target(y) not in ('binary','multiclass') or np.unique(y).size<2:
        raise ValueError('Invalid classification target')
    if method=='lasso' and task=='regression':
        model=Lasso(alpha=alpha,max_iter=10000)
    elif method=='elasticnet' and task=='regression':
        model=ElasticNet(alpha=alpha,l1_ratio=.5,max_iter=10000)
    elif method=='l1_logistic' and task=='classification':
        regularization = {'l1_ratio': 1.0} if Version(sklearn_version) >= Version('1.8') else {'penalty': 'l1'}
        model=LogisticRegression(**regularization,solver='saga',C=1/alpha,max_iter=10000,random_state=seed)
    elif method in ('random_forest','extra_trees'):
        cls={('random_forest','regression'):RandomForestRegressor,('random_forest','classification'):RandomForestClassifier,('extra_trees','regression'):ExtraTreesRegressor,('extra_trees','classification'):ExtraTreesClassifier}[method,task]
        model=cls(n_estimators=100,random_state=seed,n_jobs=1)
    else:
        raise ValueError('Unsupported method/task combination')
    linear=method in ('lasso','elasticnet','l1_logistic')
    model.fit(StandardScaler().fit_transform(x) if linear else x,y)
    scores=np.max(np.abs(np.atleast_2d(model.coef_)),axis=0) if linear else model.feature_importances_
    if not np.isfinite(scores).all() or np.count_nonzero(scores>0)<k:
        raise ValueError('Insufficient nonzero feature importance')
    indices=tuple(sorted(sorted(range(len(columns)),key=lambda i:(-scores[i],i))[:k]))
    return ModelSelectionMask(columns,indices,tuple(map(float,scores)),method)
