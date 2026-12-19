"""Training-only deterministic numeric feature filters."""
from dataclasses import dataclass
import numpy as np
from scipy.stats import rankdata

@dataclass(frozen=True)
class FeatureMask:
    columns: tuple
    indices: tuple
    removed: tuple
    method: str
    threshold: float

    @property
    def names(self):
        return tuple(self.columns[i] for i in self.indices)

    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        return _matrix(rows, self.columns)[:, self.indices]


def _matrix(rows, columns):
    x = np.asarray(rows, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(columns) or not np.isfinite(x).all():
        raise ValueError('Finite numeric feature matrix required')
    return x


def fit_feature_filter(rows, columns, *, method='variance', threshold=None):
    columns = tuple(columns)
    if not columns or any(not isinstance(c, str) or not c for c in columns) or len(set(columns)) != len(columns):
        raise ValueError('Unique feature names required')
    if method not in ('variance', 'pearson', 'spearman'):
        raise ValueError('Unknown filter method')
    threshold = float((0 if method == 'variance' else .95) if threshold is None else threshold)
    if not np.isfinite(threshold) or threshold < 0 or (method != 'variance' and not 0 < threshold <= 1):
        raise ValueError('Invalid threshold')
    x = _matrix(rows, columns)
    if len(x) < 2 or len(columns) > 4096:
        raise ValueError('Invalid training matrix size')
    kept, removed = [], []
    if method == 'variance':
        with np.errstate(over='ignore', invalid='ignore'):
            scores = np.var(x, axis=0)
        if not np.isfinite(scores).all():
            raise ValueError('Variance overflow')
        for i, score in enumerate(scores):
            if score > threshold:
                kept.append(i)
            else:
                removed.append((columns[i], 'low_variance', float(score)))
    else:
        if method == 'spearman':
            x = rankdata(x, axis=0)
        scale = np.max(np.abs(x), axis=0)
        z = x / np.where(scale == 0, 1, scale)
        z -= z.mean(axis=0)
        norm = np.linalg.norm(z, axis=0)
        z /= np.where(norm == 0, 1, norm)
        for i in range(len(columns)):
            if norm[i] == 0:
                removed.append((columns[i], 'constant', 0.0))
                continue
            match = next(((j, min(1., abs(float(z[:, j] @ z[:, i])))) for j in kept if abs(float(z[:, j] @ z[:, i])) >= threshold - 1e-14), None)
            if match is None:
                kept.append(i)
            else:
                removed.append((columns[i], columns[match[0]], match[1]))
    if not kept:
        raise ValueError('Filter would remove all features')
    return FeatureMask(columns, tuple(kept), tuple(removed), method, threshold)
