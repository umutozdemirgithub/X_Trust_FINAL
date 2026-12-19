"""Experimental OLS MICE evaluation using the current approved protocol."""
import json
import hashlib
from xtrust.application.provenance import make_provenance, canonical_json
from xtrust.science.mice_regression import evaluate_fold


def evaluate_approved(registry, prepared, rows, target, feature_names, *, m=5, sweeps=10, seed=42, scaling=()):
    manifest = prepared.manifest
    protocol = registry.require(manifest['source_sha256'], manifest['role_identity'])
    from xtrust.domain.locked_protocol import LockedProtocol
    plan = json.loads(protocol.validation_json)['plan']
    if LockedProtocol.from_prepared(prepared).with_validation(plan) != protocol:
        raise ValueError('Prepared split differs from approved protocol')
    if any(f.get('inner_folds') for f in plan['folds']):
        raise ValueError('Nested MICE evaluation not supported')
    names = list(feature_names)
    if not names or len(set(names)) != len(names) or any(not isinstance(n,str) or not n for n in names):
        raise ValueError('Invalid feature names')
    if len(rows) != manifest['source_rows'] or any(len(r)!=len(names) for r in rows):
        raise ValueError('Source matrix shape mismatch')
    # This adapter accepts explicitly selected numeric predictors, not a fitted pipeline.
    if len(plan['folds']) > 20:
        raise ValueError('MICE fold budget exceeded')
    results = []
    for i, fold in enumerate(plan['folds']):
        result = evaluate_fold(rows, target, fold['train_ids'], fold['validation_ids'], m=m, sweeps=sweeps, seed=seed, scaling=scaling)
        results.append({'fold': i+1, 'chain_ids': list(range(1,m+1)), 'result': result})
    config = dict(protocol_id=protocol.validation_id, split_id=protocol.split_id, role_identity=manifest['role_identity'], features=names, m=m, sweeps=sweeps, seed=seed, estimator='OLS', scaling=list(scaling), experimental=True, outer_holdout_used=False)
    provenance = make_provenance('mice_ols', manifest['source_sha256'], config)
    report = dict(coefficient_names=['intercept']+names, folds=results, provenance=provenance)
    report['result_sha256'] = hashlib.sha256(canonical_json(results).encode('ascii')).hexdigest()
    return report


def evaluate_bound(registry, pipeline_registry, role_registry, prepared, source_path, *, m=5, sweeps=10, seed=42):
    """Experimental raw numeric MICE with approved chain-local affine scaling."""
    from xtrust.application.data_hub import profile_file
    from xtrust.application.data_roles import DataRoles
    import math
    roles = role_registry.current
    if not isinstance(roles, DataRoles) or role_registry.multi_current is not None:
        raise ValueError('Current single-target roles required')
    manifest = prepared.manifest
    role_registry.require_model(roles.dataset_id, manifest, roles.identity)
    approval = pipeline_registry.require(prepared, roles)
    scaling = []
    for step in manifest['pipeline_spec']:
        if step['method'] not in ('standard','minmax') or step['column'] not in roles.features:
            raise ValueError('Unsupported MICE pipeline step')
        scaling.append((roles.features.index(step['column']), step['method']))
    source = profile_file(str(source_path), retain_records=True)
    if source['sha256'] != roles.dataset_id or tuple(source['columns']) != roles.columns or source['rows'] != manifest['source_rows']:
        raise ValueError('Source content or schema mismatch')
    protocol = registry.require(roles.dataset_id, roles.identity)
    plan = json.loads(protocol.validation_json)['plan']
    active = {i for f in plan['folds'] for k in ('train_ids','validation_ids') for i in f[k]}
    outer_train = {i for i,_ in prepared.partitions['train']}
    if not active <= outer_train:
        raise ValueError('Outer holdout access forbidden')
    def numeric(value):
        if not value.strip():
            return float('nan')
        result = float(value)
        if not math.isfinite(result):
            raise ValueError('Nonfinite source value')
        return result
    rows = [[float('nan')]*len(roles.features) for _ in source['records']]
    target = [float('nan')]*len(rows)
    for i in active:
        record = source['records'][i-1]
        rows[i-1] = [numeric(record[j]) for j in roles.features]
        target[i-1] = numeric(record[roles.target])
    report = evaluate_approved(registry, prepared, rows, target, [roles.columns[j] for j in roles.features], m=m, sweeps=sweeps, seed=seed, scaling=scaling)
    config = dict(report['provenance']['configuration'], pipeline_approval_id=approval.identity, source_bound=True, target=roles.columns[roles.target])
    report['provenance'] = make_provenance('mice_ols', roles.dataset_id, config)
    return report
