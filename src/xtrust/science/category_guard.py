"""Frozen categorical schema and distribution audit; never modifies source rows."""
from collections import Counter
from dataclasses import dataclass
from xtrust.science.categorical_encoding import _category


@dataclass(frozen=True)
class CategoryGuard:
    columns: tuple
    counts: tuple
    min_count: int
    policy: str

    def audit(self, rows):
        rows = tuple(rows)
        if not rows:
            raise ValueError('Empty evaluation data')
        if any(not all(c in row for c in self.columns) for row in rows):
            raise ValueError('Missing required feature column')
        result = {}
        for col, frozen in zip(self.columns, self.counts):
            train = dict(frozen)
            observed = Counter(_category(row[col]) for row in rows)
            total = sum(train.values())
            statuses = []
            for row in rows:
                k = _category(row[col])
                status = ('missing' if k is None else 'unknown' if k not in train
                          else 'rare' if train[k] < self.min_count else 'known')
                if status == 'unknown' and self.policy == 'reject':
                    raise ValueError(f'Unknown category in {col}')
                # Tagged output prevents collision with literal category labels.
                statuses.append((status, k if status == 'known' else None))
            result[col] = {'statuses': statuses,
                           'routing': [('other' if self.policy == 'other' else 'fallback') if s == 'unknown' else s for s, _ in statuses],
                           'unknown_rate': sum(s == 'unknown' for s, _ in statuses)/len(rows),
                           'missing_rate': observed.get(None, 0)/len(rows),
                           'total_variation': .5*sum(abs(train.get(k,0)/total-observed.get(k,0)/len(rows)) for k in train.keys() | observed.keys())}
        return result

    def provenance(self):
        return {'columns': list(self.columns), 'counts': [[list(p) for p in c] for c in self.counts],
                'min_count': self.min_count, 'policy': self.policy, 'fit_scope': 'train_only'}


def fit_category_guard(rows, columns, *, min_count=1, policy='fallback'):
    rows, columns = tuple(rows), tuple(columns)
    if not rows or not columns or len(set(columns)) != len(columns) or any(not isinstance(c,str) or not c for c in columns):
        raise ValueError('Invalid training schema')
    if type(min_count) is not int or min_count < 1 or policy not in ('reject','fallback','other'):
        raise ValueError('Invalid category policy')
    if any(not all(c in row for c in columns) for row in rows):
        raise ValueError('Missing required feature column')
    counts = []
    for c in columns:
        counter = Counter(_category(row[c]) for row in rows)
        if len(counter)>4096 or any(len(k)>256 for k in counter if k is not None):
            raise ValueError('Category capacity exceeded')
        counts.append(tuple(sorted(counter.items(), key=lambda p:(p[0] is not None,p[0] or ''))))
    return CategoryGuard(columns,tuple(counts),min_count,policy)
