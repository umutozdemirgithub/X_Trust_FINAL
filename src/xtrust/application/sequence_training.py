"""Strict raw CSV adapter for chronological CNN experiments."""
import hashlib
import json
import platform
from importlib.metadata import version
from xtrust.science.cnn_reporting import arena_summary, arena_csv, prediction_series
import numpy as np
from xtrust.science.cnn_catalog import run_sequence, sequence_specs, sequence_config
from xtrust.science.cnn_arena import evaluate_arena


def normalize_ui_features(features, column_count):
    """Normalize integral Qt numeric values without relaxing scientific validation."""
    result = []
    for value in features:
        if type(value) is int:
            index = value
        elif type(value) is float and value.is_integer():
            index = int(value)
        else:
            raise ValueError(f"Invalid CNN feature index type/value: {type(value).__name__}")
        if not 0 <= index < column_count or index in result:
            raise ValueError("CNN feature index out of range or duplicated")
        result.append(index)
    if not result:
        raise ValueError("Select at least one CNN feature")
    return result


def validate_sequence_roles(target, features, time, group, column_count):
    """Reject overlapping or invalid roles with actionable diagnostics."""
    if type(group) is not int or group < -1:
        raise ValueError(f"Invalid CNN group index: {group!r}")
    roles = [("target", target), ("timestamp", time)]
    roles.extend((f"feature[{j}]", i) for j, i in enumerate(features))
    if group >= 0:
        roles.append(("group", group))
    if not features:
        raise ValueError("Select at least one CNN feature")
    seen = {}
    for name, index in roles:
        if type(index) is not int or not 0 <= index < column_count:
            raise ValueError(f"Invalid CNN {name} index: {index!r} ({type(index).__name__}); columns={column_count}")
        if index in seen:
            raise ValueError(f"CNN roles must be distinct; role overlap: {name} and {seen[index]} at column {index}")
        seen[index] = name


def run_csv_sequence(records, columns, task, target, features, time, group, values, seed=42, arena=False, train_pct=60, val_pct=20):
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Invalid seed")
    if any(type(v) is not int or v < 5 for v in (train_pct, val_pct)) or train_pct + val_pct > 95:
        raise ValueError("Invalid chronological split percentages")
    if task not in ('regression', 'classification') or type(group) is not int or group < -1:
        raise ValueError('Invalid task or group role')
    validate_sequence_roles(target, features, time, group, len(columns))
    rows = list(records)
    from xtrust.science.validation import timestamp_values, key
    from xtrust.science.temporal_preprocessing import frequency_audit
    stamps=timestamp_values(rows,time)
    if group>=0 and any(not r[group].strip() for r in rows):raise ValueError("Blank sequence group")
    x = np.asarray([[float(r[i]) for i in features] for r in rows])
    y = np.asarray([float(r[target]) if task == 'regression' else r[target] for r in rows])
    if not np.isfinite(x).all() or (task == 'regression' and not np.isfinite(y).all()) or any(not r[target].strip() for r in rows):
        raise ValueError('Missing or nonfinite data is not supported')
    segments = [str(key(r[group])) for r in rows] if group >= 0 else None
    n = len(rows)
    boundaries = [(n*train_pct//100,n*(train_pct+val_pct)//100,n)]
    if arena:
        result = evaluate_arena(x,y,task=task,boundaries=boundaries,segments=segments,seed=seed,**sequence_config(task,values))
    else:
        result = run_sequence(x,y,task=task,values=values,boundaries=boundaries,segments=segments,seed=seed)
    result['manifest'].update(target=columns[target],features=[columns[i] for i in features],timestamp=columns[time],group=columns[group] if group>=0 else None,split=f'{train_pct}/{val_pct}/{100-train_pct-val_pct} raw rows')
    train_series={}
    for i,t in enumerate(stamps[:boundaries[0][0]]):
        train_series.setdefault(segments[i] if segments is not None else "(single)",[]).append(t)
    result['manifest'].update(schema_version=1, device='cpu', validation='purged_chronological',
        input_sha256=hashlib.sha256(json.dumps([list(columns), rows], ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest(),
        raw_row_count=n, configuration=sequence_config(task, values),
        runtime=dict(python=platform.python_version(), numpy=version('numpy'), torch=version('torch'), sklearn=version('scikit-learn')),
        evaluation='fixed chronological holdout', target_index_base=0,
        cadence_train_only=frequency_audit(stamps[:boundaries[0][0]]), cadence_by_series_train_only=[dict(group=g,**frequency_audit(v)) for g,v in list(train_series.items())[:50]], horizon_basis='observations_not_elapsed_time')
    return result
