"""Training-fitted novelty detectors. Invalid rows remain unassessed."""
from dataclasses import dataclass
import math
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from xtrust.science.statistics import number


def _matrix(rows, width):
    result = []
    for row in rows:
        if len(row) != width:
            raise ValueError('Feature width mismatch')
        result.append([number(v) for v in row])
    return np.asarray(result, dtype=float).reshape(-1, width)


@dataclass(frozen=True)
class NoveltyDetector:
    method: str
    width: int
    n_training: int
    scaler: object
    estimator: object

    def evaluate(self, rows):
        x = _matrix(rows, self.width)
        valid = np.isfinite(x).all(axis=1)
        result = [None] * len(x)
        if valid.any():
            scores = self.estimator.decision_function(self.scaler.transform(x[valid]))
            for i, score in zip(np.flatnonzero(valid), scores):
                result[i] = {'score': float(score), 'outlier': bool(score < 0)}
        return tuple(result)


def fit_novelty_detector(training_rows, method, contamination=.05, neighbors=20, seed=42):
    if method not in ('isolation_forest', 'lof'):
        raise ValueError('Unknown novelty method')
    if not math.isfinite(contamination) or not 0 < contamination <= .5:
        raise ValueError('Invalid contamination')
    rows = list(training_rows)
    if not rows or not len(rows[0]):
        raise ValueError('Empty training matrix')
    width = len(rows[0])
    x = _matrix(rows, width)
    x = x[np.isfinite(x).all(axis=1)]
    if len(x) < 4 or not np.any(np.ptp(x, axis=0) > 0):
        raise ValueError('Insufficient variable complete training rows')
    scaler = StandardScaler().fit(x)
    if method == 'lof':
        if type(neighbors) is not int or not 2 <= neighbors < len(x):
            raise ValueError('Invalid LOF neighbors for training size')
        estimator = LocalOutlierFactor(n_neighbors=neighbors, contamination=contamination, novelty=True)
    else:
        estimator = IsolationForest(contamination=contamination, random_state=seed, n_jobs=1)
    estimator.fit(scaler.transform(x))
    return NoveltyDetector(method, width, len(x), scaler, estimator)
