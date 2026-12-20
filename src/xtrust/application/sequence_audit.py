"""Pre-fit audit for the existing purged chronological CNN protocol."""
import hashlib
import json
import numpy as np
from xtrust.application.sequence_training import validate_sequence_roles
from xtrust.science.cnn_catalog import sequence_config
from xtrust.science.torch_cnn import ordered_windows, purged_split
from xtrust.science.validation import timestamp_values, key


def assess(records, columns, task, target, features, time, group, values,
           seed=42, arena=False, train_pct=60, val_pct=20):
    rows = list(records)
    columns, features = list(columns), list(features)
    validate_sequence_roles(target, features, time, group, len(columns))
    if len(set(columns)) != len(columns) or any(len(r) != len(columns) for r in rows):
        raise ValueError('Ambiguous schema or row width')
    if type(seed) is not int or not 0 <= seed <= 2147483647 or type(arena) is not bool:
        raise ValueError('Invalid seed or arena flag')
    if any(type(v) is not int or v < 5 for v in (train_pct, val_pct)) or train_pct + val_pct > 95:
        raise ValueError('Invalid split percentages')
    config = sequence_config(task, values)
    timestamp_values(rows, time)
    if group >= 0 and any(not r[group].strip() for r in rows):
        raise ValueError('Blank sequence group')
    x = np.asarray([[float(r[i]) for i in features] for r in rows])
    y = np.asarray([float(r[target]) if task == 'regression' else r[target] for r in rows])
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite predictors")
    if any(not r[target].strip() for r in rows) or (task == 'regression' and not np.isfinite(y).all()):
        raise ValueError('Invalid targets')
    segments = [str(key(r[group])) for r in rows] if group >= 0 else None
    _, _, m = ordered_windows(x, y, segments=segments, **{k:config[k] for k in ('length','horizon','window_stride')})
    inner, outer = len(rows)*train_pct//100, len(rows)*(train_pct+val_pct)//100
    fit = m[m.max(axis=1) < outer]
    a, b = purged_split(fit, inner, config['embargo'])
    test = m[m.min(axis=1) >= outer+config['embargo']]
    if not len(test):
        raise ValueError('No outer test windows')
    parts = [fit[a], fit[b], test]
    used = [set(p.ravel().tolist()) for p in parts]
    issues = []
    if any(used[i] & used[j] for i,j in ((0,1),(0,2),(1,2))):
        issues.append(dict(level='BLOCKER', code='window_overlap'))
    if segments is not None:
        groups = [{segments[i] for i in p} for p in used]
        if any(groups[i] & groups[j] for i,j in ((0,1),(0,2),(1,2))):
            issues.append(dict(level='WARNING', code='shared_series', detail='Within-series forecasting; not unseen-group evaluation'))
    # Lagged target values can be legitimate for forecasting, but availability
    # at inference must be established by the operator.
    for j, f in enumerate(features):
        if task == 'regression' and np.ptp(y[:inner]) > 0 and np.array_equal(x[:inner,j], y[:inner]):
            issues.append(dict(level='WARNING', code='lagged_target_copy', feature=columns[f]))
    body = dict(schema='xtrust-sequence-audit-v1', task=task, roles=[target,features,time,group],
                configuration=config, seed=seed, arena=arena, boundaries=[inner,outer,len(rows)],
                window_counts=[len(p) for p in parts], issues=issues,
                membership_sha256=hashlib.sha256(json.dumps([p.tolist() for p in parts]).encode()).hexdigest(),
                data_sha256=hashlib.sha256(json.dumps([columns,rows],ensure_ascii=False,allow_nan=False).encode()).hexdigest(),
                scope='chronological_holdout_not_one_shot_final_test')
    body['assessment_id'] = hashlib.sha256(json.dumps(body,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return body


def require(*args, assessment_id, reason='', **kwargs):
    report = assess(*args, **kwargs)
    if report['assessment_id'] != assessment_id:
        raise ValueError('Missing or stale CNN audit approval')
    if any(i['level'] == 'BLOCKER' for i in report['issues']):
        raise ValueError('CNN audit blocked')
    if not isinstance(reason,str) or len(reason)>4000:
        raise ValueError('Invalid acknowledgement')
    if report['issues'] and not reason.strip():
        raise ValueError('Warning acknowledgement required')
    return dict(report, acknowledgement=reason.strip())
