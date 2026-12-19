"""Read-only training diagnostics; recommendations never authorize transformations."""
from xtrust.science.statistics import number
from xtrust.science.outlier_detection import fit_outlier_rule


def outlier_policy(rows, columns, eligible, mode):
    if mode not in ('automatic', 'smart_guided', 'expert'):
        raise ValueError('Unknown workflow mode')
    if len(set(eligible)) != len(eligible) or any(type(j) is not int or not 0 <= j < len(columns) for j in eligible):
        raise ValueError('Invalid eligible features')
    if any(len(r) != len(columns) for r in rows):
        raise ValueError('Ragged training data')
    diagnostics, suggestions = [], []
    numeric_features = []
    for j in eligible:
        values = [r[j] for r in rows]
        observed = [v for v in values if str(v).strip()]
        if not observed or any(number(v) is None for v in observed):
            continue
        numeric_features.append(j)
        rule = fit_outlier_rule(values, 'iqr')
        flags = rule.detect(values)
        count = sum(f is True for f in flags)
        assessed = sum(f is not None for f in flags)
        diagnostics.append(dict(column=columns[j], column_index=j, status=rule.status,
                                assessed=assessed, flagged=count, lower=rule.lower, upper=rule.upper))
        if count and mode != 'expert':
            suggestions.append(dict(column_index=j, method='clip_iqr', review_only=True,
                                    reason='IQR flags require domain review; extremes may be valid'))
    multivariate = (dict(method='isolation_forest', features=numeric_features, review_only=True)
                    if mode != 'expert' and len(numeric_features) >= 2 and len(rows) >= 20 else None)
    return dict(mode=mode, scope='train_only', approval_required=True, diagnostics=diagnostics,
                suggestions=suggestions, multivariate_review=multivariate, draft_steps=[], row_removal=False)
