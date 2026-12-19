"""Frozen categorical dictionaries; explicit missing and unknown channels."""
from dataclasses import dataclass


def _category(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError('Categories must be strings or None')
    return value if value.strip() else None


@dataclass(frozen=True)
class CategoricalEncoder:
    method: str
    categories: tuple[str, ...]
    explicit_order: bool

    def transform(self, values):
        lookup = {v: i for i, v in enumerate(self.categories)}
        n = len(lookup)
        result = []
        for raw in values:
            v = _category(raw)
            code = -2 if v is None else lookup.get(v, -1)
            if self.method == 'ordinal':
                result.append(code)
            else:
                k = n if code == -2 else n+1 if code == -1 else code
                result.append(tuple(int(i == k) for i in range(n+2)))
        return tuple(result)

    def provenance(self):
        return {'method': self.method, 'categories': list(self.categories),
                'explicit_order': self.explicit_order, 'fit_scope': 'train_only',
                'unknown_code': -1, 'missing_code': -2,
                'onehot_channels': ['known_categories', 'missing', 'unknown']}


def fit_categorical(training_values, method='onehot', *, order=None):
    if method not in ('onehot', 'ordinal'):
        raise ValueError('Unknown encoding method')
    observed = {v for raw in training_values if (v := _category(raw)) is not None}
    if not observed or len(observed) > 32 or any(len(v) > 256 for v in observed):
        raise ValueError('Expected 1–32 categories of at most 256 characters')
    if order is not None:
        if method != 'ordinal' or isinstance(order, str):
            raise ValueError('Explicit order is for ordinal encoding only')
        categories = tuple(_category(v) for v in order)
        if len(categories) != len(observed) or set(categories) != observed:
            raise ValueError('Order must contain each observed category exactly once')
    else:
        categories = tuple(sorted(observed))
    return CategoricalEncoder(method, categories, order is not None)
