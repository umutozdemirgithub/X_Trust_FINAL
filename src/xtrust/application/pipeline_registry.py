"""Explicit approval of a fitted pipeline; never fits or changes data."""
from dataclasses import dataclass
import hashlib
import json
from xtrust.domain.locked_protocol import LockedProtocol


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


@dataclass(frozen=True)
class PipelineApproval:
    revision: int
    snapshot: str

    @property
    def identity(self):
        return hashlib.sha256(self.snapshot.encode()).hexdigest()


class PipelineRegistry:
    def __init__(self):
        self.revision = 0
        self.draft = None
        self.approved = None

    def publish(self, dataset_id, role_id, split_id, steps):
        if not all(isinstance(v, str) and v for v in (dataset_id, role_id, split_id)):
            raise ValueError('Dataset, roles and split required')
        if not isinstance(steps, list):
            raise ValueError('Pipeline steps must be a list')
        draft = canonical([dataset_id, role_id, split_id, steps])
        if draft != self.draft:
            self.revision += 1
            self.draft = draft

    def invalidate(self):
        self.revision += 1
        self.draft = None

    def _snapshot(self, prepared, roles):
        m = prepared.manifest
        roles_id = roles.identity
        if m.get('role_identity') != roles_id or m.get('source_sha256') != roles.dataset_id:
            raise ValueError('Fitted pipeline role or dataset mismatch')
        draft = canonical([roles.dataset_id, roles_id, LockedProtocol.from_prepared(prepared).split_id, m['pipeline_spec']])
        if draft != self.draft:
            raise ValueError('Fitted pipeline differs from current draft')
        return canonical({'draft': draft, 'manifest': m, 'columns': prepared.columns, 'partitions': prepared.partitions})

    def approve(self, prepared, roles):
        self.approved = PipelineApproval(self.revision, self._snapshot(prepared, roles))
        return self.approved

    @property
    def status(self):
        if self.approved is not None:
            return 'APPROVED' if self.approved.revision == self.revision else 'STALE'
        return 'DRAFT' if self.draft is not None else 'NOT_RUN'

    def require(self, prepared, roles):
        if self.status != 'APPROVED' or self._snapshot(prepared, roles) != self.approved.snapshot:
            raise ValueError('Current fitted pipeline approval required')
        return self.approved
