"""Training-fitted dimensionality reduction with fixed input schema."""
from dataclasses import dataclass
import numpy as np
from sklearn.decomposition import PCA, KernelPCA, TruncatedSVD
from .feature_filter import _matrix

@dataclass(frozen=True)
class Reduction:
    columns: tuple
    method: str
    estimator: object
    names: tuple
    explained_variance_ratio: tuple
    loadings: tuple

    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        result = self.estimator.transform(_matrix(rows, self.columns))
        if not np.isfinite(result).all():
            raise ValueError('Nonfinite transformed values')
        return result


def fit_reduction(rows, columns, *, method='pca', components=2, gamma=None, seed=42):
    columns = tuple(columns)
    if not columns or len(columns)>1024 or len(set(columns))!=len(columns):
        raise ValueError('Invalid feature schema')
    x = _matrix(rows, columns)
    if method not in ('pca','kernel_pca','svd'):
        raise ValueError('Unknown reduction method')
    if len(x)<3 or type(components) is not int or not 1<=components<=min(len(columns),len(x)-1):
        raise ValueError('Invalid component count')
    if not np.any(np.var(x,axis=0)>0):
        raise ValueError('Constant training matrix')
    if gamma is not None and (method!='kernel_pca' or not np.isfinite(gamma) or gamma<=0):
        raise ValueError('Invalid gamma')
    if method=='kernel_pca':
        if len(x)>2000:
            raise ValueError('Kernel PCA sample budget exceeded')
        estimator=KernelPCA(n_components=components,kernel='rbf',gamma=gamma,eigen_solver='arpack',random_state=seed)
    elif method=='pca':
        estimator=PCA(n_components=components,svd_solver='full')
    else:
        estimator=TruncatedSVD(n_components=components,random_state=seed)
    estimator.fit(x)
    ratios=np.asarray(getattr(estimator,'explained_variance_ratio_',[]))
    loadings=np.asarray(getattr(estimator,'components_',[]))
    if not np.isfinite(ratios).all() or not np.isfinite(loadings).all():
        raise ValueError('Nonfinite fitted statistics')
    return Reduction(columns,method,estimator,tuple(f'{method}_{i+1}' for i in range(components)),tuple(map(float,ratios)),tuple(tuple(map(float,r)) for r in loadings))
