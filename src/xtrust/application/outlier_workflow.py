"""Source-bound, read-only fold-local novelty analysis (raw numeric features)."""
import hashlib
import json
import math
from xtrust.application.data_hub import profile_file
from xtrust.application.data_roles import DataRoles
from xtrust.application.provenance import canonical_json, make_provenance
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.science.multivariate_outliers import fit_novelty_detector
from xtrust.science.covariance_outliers import fit_covariance_detector


def evaluate_bound(registry, pipeline_registry, role_registry, prepared, source_path,
                   method, features, *, contamination=.05, neighbors=20, components=1, seed=42):
    roles = role_registry.current
    if not isinstance(roles, DataRoles) or role_registry.multi_current is not None:
        raise ValueError('Current single-target roles required')
    role_registry.require_model(roles.dataset_id, prepared.manifest, roles.identity)
    approval = pipeline_registry.require(prepared, roles)
    features = tuple(features)
    if len(features) < 2 or len(set(features)) != len(features) or any(type(i) is not int or i not in roles.features for i in features):
        raise ValueError('Select distinct authorized features')
    protocol = registry.require(roles.dataset_id, roles.identity)
    plan = json.loads(protocol.validation_json)['plan']
    if LockedProtocol.from_prepared(prepared).with_validation(plan) != protocol:
        raise ValueError('Protocol mismatch')
    if len(plan['folds']) > 20 or any(f.get('inner_folds') for f in plan['folds']):
        raise ValueError('Unsupported fold plan')
    source = profile_file(str(source_path), retain_records=True)
    if source['sha256'] != roles.dataset_id or tuple(source['columns']) != roles.columns or source['rows'] != prepared.manifest['source_rows']:
        raise ValueError('Source content or schema mismatch')
    def matrix(ids):
        result = []
        for i in ids:
            row = []
            for j in features:
                v = source['records'][i-1][j]
                row.append(float(v) if v.strip() else float('nan'))
            result.append(row)
        return result
    results = []
    for fold in plan['folds']:
        a, b = fold['train_ids'], fold['validation_ids']
        if len(a)+len(b)>50000: raise ValueError('Fold row budget exceeded')
        x = matrix(a)
        if method in ('isolation_forest','lof'):
            detector = fit_novelty_detector(x, method, contamination, neighbors, seed)
            threshold, direction = 0., 'below'
        else:
            detector = fit_covariance_detector(x, method, contamination, components, seed)
            threshold, direction = detector.threshold, 'above'
        scores = detector.evaluate(matrix(b))
        if any(s is not None and not math.isfinite(s['score']) for s in scores):
            raise ValueError('Nonfinite anomaly score')
        results.append(dict(train_ids=a, validation_ids=b, n_fit=detector.n_training,
                            threshold=threshold, direction=direction, scores=scores))
    config = dict(method=method, features=[roles.columns[i] for i in features], contamination=contamination,
                  neighbors=neighbors, components=components, seed=seed, split_id=protocol.split_id,
                  validation_id=protocol.validation_id, role_identity=roles.identity,
                  pipeline_approval_id=approval.identity, input_space='raw_numeric',
                  outer_holdout_used=False, modifies_data=False)
    return dict(folds=results, provenance=make_provenance('outlier_analysis', roles.dataset_id, config),
                result_sha256=hashlib.sha256(canonical_json(results).encode('ascii')).hexdigest())
