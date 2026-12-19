"""Frozen training-only covariance and PCA novelty scores."""
from dataclasses import dataclass
import numpy as np
from scipy.stats import chi2
from sklearn.covariance import MinCovDet, EllipticEnvelope
from sklearn.decomposition import PCA
from xtrust.science.multivariate_outliers import _matrix


@dataclass(frozen=True)
class CovarianceDetector:
    method: str
    width: int
    n_training: int
    threshold: float
    model: object

    def evaluate(self, rows):
        x = _matrix(rows, self.width)
        valid = np.isfinite(x).all(axis=1)
        result = [None] * len(x)
        if valid.any():
            a = x[valid]
            if self.method == 'mahalanobis':
                center, precision = self.model
                d = a - center
                scores = np.einsum('ij,jk,ik->i', d, precision, d)
            elif self.method == 'pca':
                scores = np.sum((a-self.model.inverse_transform(self.model.transform(a)))**2, axis=1)
            else:
                scores = self.model.mahalanobis(a)
            for i, score in zip(np.flatnonzero(valid), scores):
                result[i] = dict(score=float(score), outlier=bool(score > self.threshold))
        return tuple(result)


def fit_covariance_detector(rows, method, contamination=.05, components=1, seed=42):
    if method not in ('mahalanobis', 'mcd', 'elliptic_envelope', 'pca'):
        raise ValueError('Unknown method')
    if not 0 < contamination < .5:
        raise ValueError('Invalid contamination')
    rows = list(rows)
    if not rows or len(rows[0]) < 2:
        raise ValueError('At least two features required')
    p = len(rows[0])
    x = _matrix(rows, p)
    x = x[np.isfinite(x).all(axis=1)]
    if len(x) < max(5, 2*p+1) or np.linalg.matrix_rank(x-x.mean(axis=0)) != p:
        raise ValueError('Insufficient or singular training matrix')
    if method == 'mahalanobis':
        model = (x.mean(axis=0), np.linalg.inv(np.cov(x, rowvar=False)))
        threshold = chi2.ppf(1-contamination, p)
    elif method == 'pca':
        if type(components) is not int or not 1 <= components < p:
            raise ValueError('Invalid PCA components')
        model = PCA(n_components=components, svd_solver='full').fit(x)
        threshold = np.quantile(np.sum((x-model.inverse_transform(model.transform(x)))**2, axis=1), 1-contamination)
    else:
        model = (MinCovDet(random_state=seed) if method == 'mcd' else EllipticEnvelope(contamination=contamination, random_state=seed)).fit(x)
        if np.linalg.matrix_rank(model.covariance_) != p:
            raise ValueError('Singular robust covariance')
        threshold = chi2.ppf(1-contamination, p) if method == 'mcd' else -model.offset_
    return CovarianceDetector(method, p, len(x), float(threshold), model)
