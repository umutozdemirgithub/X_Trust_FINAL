"""Immutable, dataset-bound role contract for workspace migration."""
from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class DataRoles:
    dataset_id: str
    columns: tuple[str, ...]
    target: int
    features: tuple[int, ...]
    timestamp: int = -1
    group: int = -1
    identifier: int = -1
    excluded: tuple[int, ...] = ()

    def __post_init__(self):
        if not self.dataset_id or not self.columns or len(set(self.columns)) != len(self.columns):
            raise ValueError('Invalid dataset schema')
        if any(not isinstance(v, tuple) for v in (self.columns, self.features, self.excluded)):
            raise ValueError('Role snapshots require immutable tuples')
        optional = (self.timestamp, self.group, self.identifier)
        if any(type(i) is not int or i < -1 for i in optional):
            raise ValueError('Invalid optional role')
        assigned = (self.target,) + self.features + tuple(i for i in optional if i != -1) + self.excluded
        if not self.features or any(type(i) is not int or not 0 <= i < len(self.columns) for i in assigned):
            raise ValueError('Invalid role index or empty features')
        if len(set(assigned)) != len(assigned) or set(assigned) != set(range(len(self.columns))):
            raise ValueError('Roles must be disjoint and exhaustive')

    @property
    def identity(self):
        payload = [self.dataset_id, self.columns, self.target, sorted(self.features), self.timestamp,
                   self.group, self.identifier, sorted(self.excluded)]
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


class DataRoleRegistry:
    """Dataset-bound single-target role snapshot; invalid drafts revoke it."""

    def __init__(self, workflow):
        self.workflow = workflow
        self.current = None
        self.multi_current = None

    def clear(self):
        self.multi_current = None
        self.current = None
        return self.workflow.update_roles(None)

    def publish(self, roles: DataRoles, dataset_id: str):
        if roles.dataset_id != dataset_id:
            self.clear()
            raise ValueError("Role snapshot belongs to another dataset")
        if self.current != roles:
            self.multi_current = None
        self.current = roles
        return self.workflow.update_roles(roles.identity)

    def publish_draft(self, dataset_id, columns, target, features, timestamp=-1, group=-1, identifier=-1):
        """Publish a complete single-target draft or revoke the previous snapshot."""
        try:
            features = tuple(features)
            assigned = {target, *features, timestamp, group, identifier}
            excluded = tuple(i for i in range(len(columns)) if i not in assigned)
            roles = DataRoles(dataset_id, tuple(columns), target, features, timestamp, group, identifier, excluded)
        except (ValueError, TypeError):
            return self.clear()
        return self.publish(roles, dataset_id)

    def publish_multi(self, dataset_id, features, targets):
        base = self.current
        try:
            if base is None or base.dataset_id != dataset_id:
                raise ValueError('Publish current data roles first')
            f = tuple(base.columns.index(n) for n in features)
            t = tuple(base.columns.index(n) for n in targets)
            assigned = set(f + t + (base.timestamp, base.group, base.identifier))
            roles = MultiTargetRoles(dataset_id, base.columns, t, f, base.timestamp,
                                    base.group, base.identifier,
                                    tuple(i for i in range(len(base.columns)) if i not in assigned))
            roles.require_holdout(dataset_id, features, targets)
        except (ValueError, TypeError):
            self.multi_current = None
            self.workflow.update('multi', None)
            raise
        self.multi_current = roles
        return roles

    def require_cnn(self, dataset_id, target, features, timestamp, group):
        """Validate a CNN request against the authoritative raw role snapshot.

        Pipeline drop steps may select a subset, never introduce other roles.
        """
        roles = self.current
        if roles is None or roles.dataset_id != dataset_id:
            raise ValueError("Publish valid data roles before CNN training")
        if (target, timestamp, group) != (roles.target, roles.timestamp, roles.group):
            raise ValueError("CNN request conflicts with central data roles")
        if not features or not set(features).issubset(roles.features):
            raise ValueError("CNN predictors conflict with central data roles")
        return roles

    def require_preprocessing(self, dataset_id, target, group, timestamp, identifier, excluded, steps, mode):
        """Reject raw-role conflicts before fitting any preprocessing worker."""
        roles = self.current
        if roles is None or roles.dataset_id != dataset_id:
            raise ValueError('Publish valid data roles before preprocessing')
        if (target, group, timestamp, identifier) != (roles.target, roles.group, roles.timestamp, roles.identifier):
            raise ValueError('Preprocessing request conflicts with central data roles')
        dropped = {s['column'] for s in steps if s['method'] == 'drop'}
        removed = set(excluded) | dropped
        required = set(roles.excluded) | ({identifier} if identifier >= 0 else set())
        if timestamp >= 0 and mode != 'chronological':
            required.add(timestamp)
        if not required <= removed or not set(roles.features) - removed:
            raise ValueError('Preprocessing predictors conflict with central data roles')
        for step in steps:
            if step['method'] != 'drop' and step['column'] not in roles.features and not (step['method']=='ts_cyclic' and step['column']==roles.timestamp and mode=='chronological'):
                raise ValueError('Transformation targets a protected role')
            if step['method'] in ('knn', 'iterative') and not set(step.get('predictors', [step.get('predictor')])) <= set(roles.features):
                raise ValueError('Imputation predictors conflict with central data roles')
        return roles

    def require_model(self, dataset_id, manifest, fitted_role_identity):
        """Bind fitted preprocessing to the current raw role snapshot."""
        roles = self.current
        if roles is None or roles.dataset_id != dataset_id or fitted_role_identity != roles.identity:
            raise ValueError("Model requires preprocessing fitted for current data roles")
        if manifest.get("source_sha256") != dataset_id or tuple(manifest.get("source_columns", ())) != roles.columns:
            raise ValueError("Fitted preprocessing dataset mismatch")
        def index(name):
            return roles.columns.index(name) if name is not None else -1
        return self.require_preprocessing(dataset_id, index(manifest.get("target")),
            index(manifest.get("group_column")), index(manifest.get("timestamp_column")),
            index(manifest.get("identifier_column")), manifest["excluded_features"],
            manifest["pipeline_spec"], manifest["split_mode"])


@dataclass(frozen=True)
class MultiTargetRoles:
    dataset_id: str
    columns: tuple[str, ...]
    targets: tuple[int, ...]
    features: tuple[int, ...]
    timestamp: int = -1
    group: int = -1
    identifier: int = -1
    excluded: tuple[int, ...] = ()

    def __post_init__(self):
        if not isinstance(self.targets, tuple) or not 2 <= len(self.targets) <= 20:
            raise ValueError('Select 2–20 targets')
        if not isinstance(self.features, tuple):
            raise ValueError('Role snapshots require immutable tuples')
        # Reuse exhaustive partition validation without treating other targets as predictors.
        DataRoles(self.dataset_id, self.columns, self.targets[0], self.features,
                  self.timestamp, self.group, self.identifier, self.excluded + self.targets[1:])

    @property
    def identity(self):
        payload = ['multi-v1', self.dataset_id, self.columns, self.targets,
                   self.features, self.timestamp, self.group, self.identifier, sorted(self.excluded)]
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()

    def require_holdout(self, dataset_id, features, targets):
        if self.dataset_id != dataset_id or self.timestamp != -1 or self.group != -1:
            raise ValueError('Random multi-target holdout requires ungrouped, non-temporal data')
        if tuple(features) != tuple(self.columns[i] for i in self.features) or tuple(targets) != tuple(self.columns[i] for i in self.targets):
            raise ValueError('Multi-target request conflicts with registered roles')
        return self
