"""Deterministic, target-independent mathematical feature transformations."""
from dataclasses import dataclass
import numpy as np

METHODS = {'log', 'log1p', 'sqrt', 'square', 'reciprocal', 'signed_log1p', 'abs', 'exp'}

@dataclass(frozen=True)
class MathematicalSchema:
    columns: tuple[str, ...]
    operations: tuple[tuple[str, str], ...]

    @property
    def names(self):
        return tuple(f'math:{self.columns.index(c)}:{m}' for c, m in self.operations)

    def transform(self, rows, columns):
        if tuple(columns) != self.columns:
            raise ValueError('Feature schema mismatch')
        x = np.asarray(rows, dtype=float)
        if x.ndim != 2 or x.shape[1] != len(self.columns) or not np.isfinite(x).all():
            raise ValueError('Finite numeric feature matrix required')
        out = []
        with np.errstate(all='ignore'):
            for c, m in self.operations:
                v = x[:, self.columns.index(c)]
                if ((m == 'log' and np.any(v <= 0)) or
                    (m == 'log1p' and np.any(v <= -1)) or
                    (m == 'sqrt' and np.any(v < 0)) or
                    (m == 'reciprocal' and np.any(v == 0))):
                    raise ValueError(f'Invalid domain: {c}/{m}')
                f = {'log': np.log, 'log1p': np.log1p, 'sqrt': np.sqrt,
                     'square': np.square, 'reciprocal': np.reciprocal,
                     'signed_log1p': lambda a: np.sign(a)*np.log1p(np.abs(a)),
                     'abs': np.abs, 'exp': np.exp}[m]
                y = f(v)
                if not np.isfinite(y).all():
                    raise ValueError(f'Nonfinite transformation: {c}/{m}')
                out.append(y)
        return np.column_stack(out)


def fit_mathematical(columns, operations, *, max_features=1024):
    columns = tuple(columns)
    operations = tuple(tuple(op) for op in operations)
    if not columns or any(not isinstance(c, str) or not c for c in columns) or len(set(columns)) != len(columns):
        raise ValueError('Unique feature names required')
    if type(max_features) is not int or not 1 <= max_features <= 10000 or not 1 <= len(operations) <= max_features:
        raise ValueError('Invalid feature budget')
    if any(len(op) != 2 or op[0] not in columns or op[1] not in METHODS for op in operations):
        raise ValueError('Invalid mathematical operation')
    if len(set(operations)) != len(operations):
        raise ValueError('Duplicate operation')
    return MathematicalSchema(columns, operations)
