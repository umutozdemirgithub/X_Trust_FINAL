"""Immutable identities for existing split and validation artifacts.

This is an artifact contract, not a new splitter or a training authorization gate.
"""
from dataclasses import dataclass
import hashlib
import json


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _ids(values, limit):
    result = tuple(values)
    if not result or any(type(i) is not int or not 1 <= i <= limit for i in result) or len(set(result)) != len(result):
        raise ValueError('Invalid or duplicate source row IDs')
    return result


@dataclass(frozen=True)
class LockedProtocol:
    split_json: str
    validation_json: str | None = None

    @property
    def split_id(self):
        return _digest(self.split_json)

    @property
    def validation_id(self):
        return _digest(self.validation_json) if self.validation_json is not None else None

    @classmethod
    def from_prepared(cls, prepared):
        m = prepared.manifest
        parts = {k: _ids((i for i, _ in prepared.partitions[k]), m['source_rows']) for k in ('train', 'validation', 'test')}
        if sum(map(len, parts.values())) != len(set().union(*map(set, parts.values()))):
            raise ValueError('Overlapping outer partitions')
        config = {k: m.get(k) for k in ('source_sha256', 'role_identity', 'source_columns', 'target', 'group_column', 'timestamp_column', 'split_mode', 'seed', 'requested_percent', 'deduplicate', 'excluded_features', 'identifier_column')}
        return cls(_canonical(dict(schema='xtrust-locked-split-v1', config=config, partitions=parts)))

    def with_validation(self, plan):
        split = json.loads(self.split_json)
        if plan['source_sha256'] != split['config']['source_sha256']:
            raise ValueError('Validation dataset mismatch')
        if plan.get('outer_holdout_used') is not False:
            raise ValueError('Outer holdout access forbidden')
        if plan.get('split_id') != self.split_id:
            raise ValueError('Validation split identity mismatch')
        train = set(split['partitions']['train'])
        if not plan['folds']:
            raise ValueError('Empty validation plan')
        for fold in plan['folds']:
            a = set(_ids(fold['train_ids'], max(train)))
            b = set(_ids(fold['validation_ids'], max(train)))
            if a & b or not (a | b) <= train:
                raise ValueError('Fold overlap or outer holdout access')
            for inner in fold.get('inner_folds', []):
                x = set(_ids(inner['train_ids'], max(train)))
                y = set(_ids(inner['validation_ids'], max(train)))
                if x & y or not (x | y) <= a:
                    raise ValueError('Inner fold escapes outer training')
        return LockedProtocol(self.split_json, _canonical(dict(schema='xtrust-locked-validation-v1', split_id=self.split_id, plan={k: v for k, v in plan.items() if k != "validation_id"})))


def training_plan(protocol, prepared, mode, k, seed, gap):
    """Resolve an approved snapshot without regenerating fold membership."""
    if not isinstance(protocol, LockedProtocol) or protocol.validation_json is None:
        raise ValueError('Approved protocol required')
    split = LockedProtocol.from_prepared(prepared)
    plan = json.loads(protocol.validation_json)['plan']
    if split.with_validation(plan) != protocol:
        raise ValueError('Prepared split differs from locked protocol')
    if mode in ('holdout', 'test'):
        return None
    if (plan['mode'], plan.get('k', len(plan['folds'])), plan['seed'], plan['gap']) != (mode, k, seed, gap if mode in ('walk', 'sliding') else 0):
        raise ValueError('Training configuration differs from locked validation plan')
    return plan


