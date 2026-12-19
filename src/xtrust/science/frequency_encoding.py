"""Frozen training-only category counts with explicit missing/unknown status."""
from collections import Counter
from dataclasses import dataclass
from xtrust.science.categorical_encoding import _category


@dataclass(frozen=True)
class FrequencyEncoder:
    method: str
    counts: tuple
    total: int
    min_count: int

    def transform(self, values):
        lookup = dict(self.counts)
        rare_total = sum(n for k, n in self.counts if k is not None and n < self.min_count)
        result = []
        for raw in values:
            key = _category(raw)
            n = lookup.get(key, 0)
            status = 'missing' if key is None else 'unknown' if key not in lookup else 'rare' if n < self.min_count else 'known'
            if status == 'rare':
                n = rare_total
            result.append((n if self.method == 'count' else n / self.total, status))
        return tuple(result)

    def provenance(self):
        return {'method': self.method, 'counts': [list(p) for p in self.counts],
                'total': self.total, 'min_count': self.min_count,
                'fit_scope': 'train_only', 'unknown_value': 0,
                'missing_policy': 'separate', 'rare_policy': 'pooled_observed_only'}


def fit_frequency(training_values, method='frequency', *, min_count=1):
    if method not in ('frequency', 'count'):
        raise ValueError('Unknown encoding method')
    if type(min_count) is not int or min_count < 1:
        raise ValueError('min_count must be a positive integer')
    counts = Counter(_category(v) for v in training_values)
    total = sum(counts.values())
    if not total or len(counts) > 4096 or any(len(k) > 256 for k in counts if k is not None):
        raise ValueError('Invalid training category cardinality or length')
    return FrequencyEncoder(method, tuple(sorted(counts.items(), key=lambda p: (p[0] is not None, p[0] or ''))), total, min_count)
