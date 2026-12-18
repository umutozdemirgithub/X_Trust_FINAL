"""Explicit multi-target fold fitting; raw numeric predictors only, no outer-fit assets."""
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.multioutput import MultiOutputClassifier, MultiOutputRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from threadpoolctl import threadpool_limits
from xtrust.science.multilabel_metrics import evaluate
from xtrust.science.model_catalog import build, configuration


def fit_fold(x, y, train_indices, evaluation_indices, target_names, task, seed=42, name=None, params=None):
    """Fit independent targets on explicit disjoint row indices; return held-out metrics."""
    x=np.asarray(x,dtype=float); y=np.asarray(y,dtype=float)
    names=list(target_names)
    if task not in ('multilabel','multioutput_regression'):
        raise ValueError('Unsupported multi-target task')
    if x.ndim!=2 or y.ndim!=2 or len(x)!=len(y) or not x.shape[1] or not 2<=len(names)<=20 or y.shape[1]!=len(names) or len(set(names))!=len(names):
        raise ValueError('Invalid predictor/target dimensions')
    if np.isinf(x).any() or not np.isfinite(y).all():
        raise ValueError('Nonfinite data')
    tr=np.asarray(train_indices); va=np.asarray(evaluation_indices)
    for idx in (tr,va):
        if idx.ndim!=1 or idx.dtype.kind not in 'iu' or not len(idx) or len(np.unique(idx))!=len(idx) or idx.min()<0 or idx.max()>=len(x):
            raise ValueError('Invalid fold indices')
    if np.intersect1d(tr,va).size or np.isnan(x[tr]).all(axis=0).any():
        raise ValueError('Overlapping fold or empty training predictor')
    if task=='multilabel':
        if not np.isin(y,[0,1]).all() or any(len(np.unique(y[tr,i]))!=2 for i in range(y.shape[1])):
            raise ValueError('Each training label must contain both binary classes')
        name=name or "logistic"
        if name not in ("logistic","tree","rf","extra","mlp"): raise ValueError("Unsupported multi-label model")
        estimator=MultiOutputClassifier(build("classification",name,configuration("classification",name,params or {}),seed,len(tr)*len(names),x.shape[1]),n_jobs=1)
    else:
        name=name or "ridge"
        if name not in ("ridge","linear","tree_reg","rf","extra","mlp"): raise ValueError("Unsupported multi-output model")
        estimator=MultiOutputRegressor(build("regression",name,configuration("regression",name,params or {}),seed,len(tr)*len(names),x.shape[1]),n_jobs=1)
    model=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),estimator)
    with threadpool_limits(limits=1):
        model.fit(x[tr],y[tr]); p=model.predict(x[va])
        if task=='multilabel':
            prob=np.column_stack([a[:,list(e.classes_).index(1)] for a,e in zip(model.predict_proba(x[va]),estimator.estimators_)])
            report=evaluate(y[va],p,names,prob)
            report['probabilities']=prob.tolist()
        else:
            report={'per_target':[{'target':n,'MAE':float(mean_absolute_error(y[va,i],p[:,i])),'RMSE':float(np.sqrt(mean_squared_error(y[va,i],p[:,i]))),'R2':float(r2_score(y[va,i],p[:,i])) if len(va)>1 and np.ptp(y[va,i])>0 else None} for i,n in enumerate(names)]}
    return dict(report, predictions=p.tolist(), evaluation_indices=va.tolist(), fit_scope='fold_train_only')
