"""Independent exploratory multi-target audit; no estimator fitting."""
import hashlib
import json
import numpy as np


def assess(records, features, targets, folds):
    features, targets = list(features), list(targets)
    if not features or not 2 <= len(targets) <= 20 or len(set(features + targets)) != len(features + targets):
        raise ValueError('Invalid multi-target roles')
    def numeric(v):
        return np.nan if v is None or v == '' else float(v)
    x = np.asarray([[numeric(r[f]) for f in features] for r in records], dtype=float)
    y = np.asarray([[numeric(r[t]) for t in targets] for r in records], dtype=float)
    if not len(records) or np.isinf(x).any() or not np.isfinite(y).all():
        raise ValueError('Invalid numeric data')
    issues, membership = [], []
    def issue(level, code, fold, **details):
        issues.append(dict(level=level, code=code, fold=fold, **details))
    def signature(row):
        return tuple(None if np.isnan(v) else float(v) for v in row)
    for i, fold in enumerate(folds):
        tr, va = (np.asarray(fold[k]) for k in ('train_indices', 'evaluation_indices'))
        for idx in (tr, va):
            if idx.ndim != 1 or idx.dtype.kind not in 'iu' or not len(idx) or len(set(idx)) != len(idx) or idx.min() < 0 or idx.max() >= len(x):
                raise ValueError('Invalid fold membership')
        membership.append([tr.tolist(), va.tolist()])
        if set(tr) & set(va):
            issue('BLOCKER', 'row_overlap', i)
        if {signature(r) for r in x[tr]} & {signature(r) for r in x[va]}:
            issue('BLOCKER', 'predictor_overlap', i)
        for j, f in enumerate(features):
            a = x[tr, j]
            if np.isnan(a).all():
                issue('BLOCKER', 'empty_predictor', i, feature=f)
            for k, t in enumerate(targets):
                b = y[tr, k]; valid = np.isfinite(a)
                if valid.all() and np.array_equal(a, b) and np.ptp(b) > 0:
                    issue('BLOCKER', 'target_copy', i, feature=f, target=t)
                elif valid.sum() >= 3 and np.ptp(a[valid]) > 0 and np.ptp(b[valid]) > 0:
                    if abs(np.corrcoef(a[valid], b[valid])[0, 1]) >= .995:
                        issue('WARNING', 'high_correlation', i, feature=f, target=t)
    if not membership:
        raise ValueError('At least one fold required')
    body = dict(schema='xtrust-multi-audit-v1', features=features, targets=targets,
                membership=membership, issues=issues,
                data_sha256=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest(),
                scope='exploratory_validation_only')
    body['assessment_id'] = hashlib.sha256(json.dumps(body, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return body


def require(records, features, targets, folds, assessment_id, reason=''):
    report = assess(records, features, targets, folds)
    if report['assessment_id'] != assessment_id:
        raise ValueError('Stale or missing multi-target audit approval')
    if any(i['level'] == 'BLOCKER' for i in report['issues']):
        raise ValueError('Multi-target audit blocked')
    if any(i['level'] == 'WARNING' for i in report['issues']) and not reason.strip():
        raise ValueError('Warning acknowledgement required')
    return dict(report, acknowledgement=reason.strip())
