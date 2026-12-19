"""JSON-safe frozen feature transforms; no executable deserialization."""
import hashlib
import json
import numpy as np
from .feature_filter import _matrix
from .feature_engineering import PolynomialSchema
from .mathematical_features import fit_mathematical
from .dimensionality_reduction import Reduction


def _digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def freeze_feature_fold(fold):
    steps = []
    for obj in fold['fitted']:
        s = {'columns': list(obj.columns), 'names': list(obj.names)}
        if isinstance(obj, PolynomialSchema):
            s.update(kind='polynomial', terms=[list(t) for t in obj.terms])
        elif hasattr(obj, 'operations'):
            s.update(kind='mathematical', operations=[list(t) for t in obj.operations])
        elif hasattr(obj, 'indices'):
            s.update(kind='mask', indices=list(map(int, obj.indices)))
        elif isinstance(obj, Reduction) and obj.method in ('pca', 'svd'):
            s.update(kind='linear', components=obj.estimator.components_.tolist(), center=getattr(obj.estimator, 'mean_', np.zeros(len(obj.columns))).tolist())
        elif isinstance(obj, Reduction) and obj.method == 'kernel_pca':
            e = obj.estimator
            s.update(kind='rbf', reference=e.X_fit_.tolist(), gamma=float(e.gamma_),
                     row_mean=e._centerer.K_fit_rows_.tolist(), grand_mean=float(e._centerer.K_fit_all_),
                     vectors=e.eigenvectors_.tolist(), eigenvalues=e.eigenvalues_.tolist())
        else:
            raise ValueError('Unsupported frozen feature transform')
        steps.append(s)
    payload = {'version': 1, 'steps': steps}
    return {'payload': payload, 'sha256': _digest(payload)}


def replay_feature_fold(envelope, rows, columns):
    p = envelope['payload']
    if p.get('version') != 1 or envelope.get('sha256') != _digest(p):
        raise ValueError('Invalid feature manifest')
    columns = tuple(columns)
    x = _matrix(rows, columns)
    for s in p['steps']:
        if tuple(s['columns']) != columns:
            raise ValueError('Feature schema mismatch')
        kind = s['kind']
        if kind == 'mask':
            idx = s['indices']
            if not idx or len(set(idx)) != len(idx) or any(type(i) is not int or not 0 <= i < len(columns) for i in idx):
                raise ValueError('Invalid mask')
            names = tuple(columns[i] for i in idx)
            x = x[:, idx]
        elif kind == 'polynomial':
            terms = tuple(tuple(t) for t in s['terms'])
            if not terms or len(terms)>10000 or any(not 1<=len(t)<=4 or any(type(i) is not int or not 0<=i<len(columns) for i in t) for t in terms):
                raise ValueError('Invalid polynomial terms')
            obj = PolynomialSchema(columns, terms)
            names, x = obj.names, obj.transform(x, columns)
        elif kind == 'mathematical':
            obj = fit_mathematical(columns, s['operations'], max_features=10000)
            names, x = obj.names, obj.transform(x, columns)
        elif kind == 'linear':
            c = np.asarray(s['components'], dtype=float); m = np.asarray(s['center'], dtype=float)
            if c.ndim != 2 or c.shape[1] != len(columns) or m.shape != (len(columns),) or not np.isfinite(c).all() or not np.isfinite(m).all():
                raise ValueError('Invalid linear transform')
            names = tuple(s['names']); x = (x-m) @ c.T
        elif kind == 'rbf':
            from sklearn.metrics.pairwise import rbf_kernel
            r = np.asarray(s['reference'], dtype=float)
            v = np.asarray(s['vectors'], dtype=float)
            l = np.asarray(s['eigenvalues'], dtype=float)
            m = np.asarray(s['row_mean'], dtype=float)
            g, gamma = float(s['grand_mean']), float(s['gamma'])
            names = tuple(s['names'])
            if (r.ndim != 2 or not 3 <= len(r) <= 2000 or r.shape[1] != len(columns)
                    or v.shape != (len(r), len(names)) or l.shape != (len(names),)
                    or m.shape != (len(r),) or np.any(l < 0) or gamma <= 0
                    or not all(np.isfinite(a).all() for a in (r,v,l,m,g,gamma))):
                raise ValueError('Invalid RBF transform')
            scaled = np.zeros_like(v)
            positive = l > 0
            scaled[:, positive] = v[:, positive] / np.sqrt(l[positive])
            chunks = []
            for start in range(0, len(x), 256):
                k = rbf_kernel(x[start:start+256], r, gamma=gamma)
                k = k - m - k.mean(axis=1, keepdims=True) + g
                chunks.append(k @ scaled)
            x = np.concatenate(chunks) if chunks else np.empty((0,len(names)))
        else:
            raise ValueError('Unsupported frozen feature transform')
        if tuple(s['names']) != names or len(names)!=x.shape[1] or len(set(names))!=len(names) or not np.isfinite(x).all():
            raise ValueError('Invalid output schema')
        columns = names
    return x, columns
