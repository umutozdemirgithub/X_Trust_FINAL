"""Training-only, role-filtered draft suggestions; never approves or fits a pipeline."""
from xtrust.science.statistics import number


def imputation_policy(rows, columns, eligible, mode):
    if mode not in ('automatic', 'smart_guided', 'expert'):
        raise ValueError('Unknown workflow mode')
    if len(set(eligible)) != len(eligible) or any(type(j) is not int or not 0 <= j < len(columns) for j in eligible):
        raise ValueError('Invalid eligible features')
    if any(len(r) != len(columns) for r in rows):
        raise ValueError('Ragged training data')
    suggestions, reviews = [], []
    for j in eligible:
        values = [str(r[j]).strip() for r in rows]
        observed = [v for v in values if v]
        missing = len(values)-len(observed)
        if not missing:
            continue
        numeric = sum(number(v) is not None for v in observed)
        if not observed or missing/len(values) >= .4 or any(v.lower() in ('nan','inf','+inf','-inf','infinity','+infinity','-infinity') for v in observed) or 0 < numeric < len(observed):
            reviews.append(dict(column=columns[j], column_index=j, missing=missing))
            continue
        if mode != 'expert':
            suggestions.append(dict(column=columns[j], column_index=j, method='median' if numeric else 'mode', missing=missing))
    return dict(mode=mode, scope='train_only', approval_required=True, suggestions=suggestions, reviews=reviews,
                draft_steps=[dict(column=s['column_index'],method=s['method']) for s in suggestions] if mode=='automatic' else [])
