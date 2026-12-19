"""Read-only encoding/scaling diagnostics for explicitly eligible training features."""
import numpy as np
from xtrust.science.statistics import number


def encoding_advisor(rows, columns, eligible, mode):
    if mode not in ('automatic', 'smart_guided', 'expert'):
        raise ValueError('Unknown workflow mode')
    eligible = tuple(eligible)
    if len(set(eligible)) != len(eligible) or any(type(j) is not int or not 0 <= j < len(columns) for j in eligible):
        raise ValueError('Invalid eligible features')
    if any(len(r) != len(columns) for r in rows):
        raise ValueError('Ragged training data')
    diagnostics, suggestions = [], []
    for j in eligible:
        observed = [r[j] for r in rows if r[j] is not None and str(r[j]).strip()]
        numeric = [number(v) for v in observed]
        d = dict(column=columns[j], column_index=j, missing=len(rows)-len(observed))
        method = None
        if not observed:
            d.update(kind='empty')
        elif all(v is not None for v in numeric):
            x = np.asarray(numeric, dtype=float)
            d.update(kind='numeric', minimum=float(x.min()), maximum=float(x.max()), unique=int(len(np.unique(x))))
            if len(x) >= 2 and x.min() != x.max():
                method = 'standard'
        else:
            count = len(set(map(str, observed)))
            d.update(kind='categorical', cardinality=count)
            if 1 < count <= 32:
                method = 'one_hot'
            elif 32 < count <= 4096:
                method = 'frequency'
        diagnostics.append(d)
        if method and mode != 'expert':
            suggestions.append(dict(column_index=j, method=method, review_only=True,
                                    reason='Heuristic candidate; validate against task and model'))
    return dict(scope='train_only', mode=mode, diagnostics=diagnostics, suggestions=suggestions,
                approval_required=True, draft_steps=[])


def comparison_histogram(before, after, bins=20):
    """Paired finite observations, common edges; counts rather than densities."""
    if type(bins) is not int or not 2 <= bins <= 100:
        raise ValueError('Invalid bin count')
    before, after = tuple(before), tuple(after)
    if len(before) != len(after):
        raise ValueError('Unpaired observations')
    pairs = [(x,y) for a,b in zip(before,after) if (x := number(a)) is not None and (y := number(b)) is not None]
    if not pairs:
        raise ValueError('No finite pairs')
    x,y = np.asarray(pairs).T
    edges = np.histogram_bin_edges(np.concatenate((x,y)), bins=bins)
    if not np.all(np.isfinite(edges)) or not np.all(np.diff(edges)>0):
        raise ValueError('Invalid histogram edges')
    return dict(edges=edges.tolist(), before=np.histogram(x,edges)[0].tolist(),
                after=np.histogram(y,edges)[0].tolist(), paired=len(pairs), excluded=len(before)-len(pairs))
