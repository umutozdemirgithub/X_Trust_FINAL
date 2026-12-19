"""Explicit fold-local feature engineering adapter; no global registry mutation."""
from .feature_filter import _matrix
from .feature_engineering import fit_polynomial
from .mathematical_features import fit_mathematical
from .feature_filter import fit_feature_filter
from .statistical_selection import fit_statistical_selection
from .recursive_selection import fit_recursive_selection
from .model_based_selection import fit_model_selection
from .shadow_selection import fit_shadow_selection
from .dimensionality_reduction import fit_reduction
import numpy as np


_FEATURE_METHODS = {
    'polynomial': (fit_polynomial, 1, None),
    'mathematical': (fit_mathematical, 1, None),
    'filter': (fit_feature_filter, 2, ('variance','pearson','spearman')),
    'reduction': (fit_reduction, 2, ('pca','kernel_pca','svd')),
    'statistical': (fit_statistical_selection, 3, ('anova','chi2','f_regression','mi_classification','mi_regression')),
    'recursive': (fit_recursive_selection, 3, ('rfe','rfecv')),
    'model': (fit_model_selection, 3, ('lasso','elasticnet','l1_logistic','random_forest','extra_trees')),
    'shadow': (fit_shadow_selection, 3, ('shadow','permutation','shadow_binomial')),
}


def validate_feature_steps(steps, *, protocol='iid'):
    import inspect
    if not isinstance(steps, list) or len(steps)>32:
        raise ValueError('Invalid feature steps')
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get('kind'), str) or step['kind'] not in _FEATURE_METHODS:
            raise ValueError('Unknown feature step')
        kind=step['kind']; factory, n, methods=_FEATURE_METHODS[kind]
        params={k:v for k,v in step.items() if k!='kind'}
        try:
            bound=inspect.signature(factory).bind(*([None]*n), **params)
        except TypeError as exc:
            raise ValueError('Invalid feature parameters') from exc
        bound.apply_defaults()
        method=bound.arguments.get('method')
        if methods is not None and method not in methods:
            raise ValueError('Unknown feature method')
        if protocol!='iid' and (kind=='shadow' or (kind=='recursive' and method=='rfecv')):
            raise ValueError('Inner protocol not supported')


def fit_feature_fold(rows, columns, target, train_indices, validation_indices, steps, *, protocol='iid'):
    columns=tuple(columns); x=_matrix(rows,columns); y=np.asarray(target)
    if len(y)!=len(x): raise ValueError('Target length mismatch')
    def indices(values):
        a=np.asarray(values)
        if a.ndim!=1 or a.dtype.kind not in 'iu' or not len(a) or len(set(a))!=len(a) or np.any(a<0) or np.any(a>=len(x)):
            raise ValueError('Invalid fold indices')
        return a
    tr=indices(train_indices); va=indices(validation_indices)
    if set(tr)&set(va): raise ValueError('Fold overlap')
    if protocol not in ('iid','group','chronological'): raise ValueError('Unknown protocol')
    if protocol=='chronological' and max(tr)>=min(va): raise ValueError('Chronology violation')
    validate_feature_steps(steps, protocol=protocol)
    a,b=x[tr],x[va]; fitted=[]
    for step in steps:
        params=dict(step); kind=params.pop('kind')
        if kind=='polynomial': obj=fit_polynomial(columns,**params)
        elif kind=='mathematical': obj=fit_mathematical(columns,**params)
        elif kind=='filter': obj=fit_feature_filter(a,columns,**params)
        elif kind=='reduction': obj=fit_reduction(a,columns,**params)
        else:
            factories={'statistical':fit_statistical_selection,'recursive':fit_recursive_selection,'model':fit_model_selection,'shadow':fit_shadow_selection}
            if kind not in factories: raise ValueError('Unknown feature step')
            if protocol!='iid' and (kind=='shadow' or (kind=='recursive' and params.get('method')=='rfecv')):
                raise ValueError('Inner protocol not supported')
            obj=factories[kind](a,columns,y[tr],**params)
        a,b=obj.transform(a,columns),obj.transform(b,columns)
        columns=tuple(obj.names); fitted.append(obj)
    return {'train':a,'validation':b,'columns':columns,'fitted':tuple(fitted),'train_indices':tuple(map(int,tr)),'validation_indices':tuple(map(int,va))}
