"""Structural isolation checks and training-only statistical risk indicators."""
import math
from xtrust.science.validation import timestamp_values, key as canonical_key


def audit_leakage(records, prepared, protocol=None):
    m = prepared.manifest
    columns = m['source_columns']
    issues = []
    def flag(kind, severity='critical', **details):
        issues.append(dict(kind=kind, severity=severity, **details))
    if len(records) != m['source_rows'] or any(len(r) != len(columns) for r in records):
        flag('source_shape_mismatch')
        return {'issues': issues, 'blocked': True}
    parts = {k: [i for i, _ in prepared.partitions[k]] for k in ('train','validation','test')}
    ids = [i for part in parts.values() for i in part]
    if any(type(i) is not int or not 1 <= i <= len(records) for i in ids) or len(ids) != len(set(ids)):
        flag('partition_membership_invalid')
        return {'issues': issues, 'blocked': True}
    if protocol is not None:
        from xtrust.domain.locked_protocol import LockedProtocol
        import json
        try:
            if LockedProtocol.from_prepared(prepared).with_validation(json.loads(protocol.validation_json)['plan']) != protocol:
                raise ValueError('Mismatch')
        except (ValueError, TypeError, KeyError, AttributeError):
            flag('protocol_mismatch')
    from xtrust.science.temporal_preprocessing import TEMPORAL
    from xtrust.science.preprocessing import ORDERED
    temporal=[s for s in m.get("steps",[]) if s.get("method") in TEMPORAL]
    causal_scope=(m.get("fit_scope")=="train_fit_and_partition_local_ordered"
                  and m.get("split_mode")=="chronological" and bool(temporal)
                  and not any(s["method"] in ORDERED for s in m["pipeline_spec"])
                  and len(temporal)==sum(s["method"] in TEMPORAL for s in m["pipeline_spec"])
                  and all(s.get("history_scope")=="partition_and_group_local"
                          and s.get("future_values") is False and s.get("cross_partition") is False
                          and s.get("fit_scope")=="causal_partition_local" for s in temporal))
    if (m.get('fit_scope') != 'train_only' and not causal_scope) or m.get('retrospective_future_values'):
        flag('unsafe_preprocessing_scope')
    target = columns.index(m['target'])
    protected = {columns[i] for i in (m.get('excluded_features') or [])} | {m.get(k) for k in ('target','group_column','timestamp_column','identifier_column')}
    dropped = {columns[s['column']] for s in m['pipeline_spec'] if s['method']=='drop'}
    features = [j for j,c in enumerate(columns) if c not in protected | dropped]
    def check_keys(kind, key):
        seen = {}
        for part, members in parts.items():
            for i in members:
                value = key(records[i-1])
                if value in seen and seen[value] != part:
                    flag(kind)
                    return
                seen[value] = part
    check_keys('duplicate_partition_overlap', lambda r: tuple(r))
    if features:
        check_keys('predictor_partition_overlap', lambda r: tuple(canonical_key(r[j]) for j in features))
    if m.get('group_column'):
        j = columns.index(m['group_column'])
        check_keys('group_partition_overlap', lambda r: canonical_key(r[j]))
    if m.get('split_mode') == 'chronological':
        times = timestamp_values(records, columns.index(m['timestamp_column']))
        for a,b in zip(('train','validation'),('validation','test')):
            if parts[a] and parts[b] and max(times[i-1] for i in parts[a]) >= min(times[i-1] for i in parts[b]):
                flag('temporal_partition_overlap')
    train = [records[i-1] for i in parts['train']]
    import numpy as np
    for j in features:
        if train and all(canonical_key(r[j]) == canonical_key(r[target]) for r in train):
            flag('exact_target_copy', column=columns[j]); continue
        try:
            x = np.asarray([float(r[j]) for r in train]); y = np.asarray([float(r[target]) for r in train])
        except (ValueError, TypeError):
            continue
        valid = np.isfinite(x) & np.isfinite(y)
        x,y=x[valid],y[valid]
        if len(x)>=5 and np.std(x)>0 and np.std(y)>0:
            corr=float(np.corrcoef(x,y)[0,1])
            if math.isfinite(corr) and abs(corr)>=.995:
                flag('high_target_correlation','review',column=columns[j],correlation=corr)
    return {'schema':'xtrust-leakage-audit-v1','issues':issues,'blocked':any(i['severity']=='critical' for i in issues),'statistical_scope':'train_only','limitation':'Structural checks inspect partition keys; statistical indicators do not certify absence of leakage.'}


def require_safe(records, prepared, protocol=None):
    report=audit_leakage(records,prepared,protocol)
    if report['blocked']:
        raise ValueError('Leakage audit blocked training: '+', '.join(i['kind'] for i in report['issues'] if i['severity']=='critical'))
    return report
