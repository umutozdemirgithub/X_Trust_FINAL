"""Approval and persistence services; domain contract re-exported for compatibility."""
import json
from xtrust.domain.locked_protocol import LockedProtocol, training_plan, _canonical

class ProtocolRegistry:
    """In-memory approval registry; historical approvals remain immutable.

    Callers must explicitly approve a staged protocol before requesting it.
    UI and engine integration are separate responsibilities.
    """
    def __init__(self, workflow):
        self._workflow = workflow
        self._draft = None
        self._active = None
        self._history = {}

    @property
    def history(self):
        return tuple(self._history.values())

    def stage(self, protocol):
        if not isinstance(protocol, LockedProtocol) or protocol.validation_id is None:
            raise ValueError('Complete split and validation required')
        split = json.loads(protocol.split_json)
        validation = json.loads(protocol.validation_json)
        if protocol.with_validation(validation['plan']) != protocol:
            raise ValueError('Invalid validation artifact')
        if split['config'].get('role_identity') != self._workflow.role_identity:
            raise ValueError('Role identity mismatch')
        if protocol != self._draft:
            self._active = None
            self._workflow.update_protocol(None)
        self._draft = protocol
        return protocol.validation_id

    def approve(self, expected_id):
        if self._draft is None or self._draft.validation_id != expected_id:
            raise ValueError('Draft changed or missing')
        if json.loads(self._draft.split_json)['config'].get('role_identity') != self._workflow.role_identity:
            raise ValueError('Role identity mismatch')
        self._active = self._draft
        self._history[expected_id] = self._active
        self._workflow.update_protocol(expected_id)
        return self._active

    def require(self, dataset_id, role_id):
        p = self._active
        if p is None or self._workflow.protocol_identity != p.validation_id:
            raise ValueError('Approved current protocol required')
        config = json.loads(p.split_json)['config']
        if not role_id or role_id != self._workflow.role_identity or config.get('role_identity') != role_id or config.get('source_sha256') != dataset_id:
            raise ValueError('Protocol provenance mismatch')
        return p

    def revoke(self):
        self._active = self._draft = None
        self._workflow.update_protocol(None)


def export_protocol(protocol):
    """Portable data-only snapshot; never transfers authorization."""
    if protocol.validation_json is None:
        raise ValueError('Complete protocol required')
    return _canonical(dict(schema='xtrust-protocol-export-v1', split=json.loads(protocol.split_json), validation=json.loads(protocol.validation_json), split_id=protocol.split_id, validation_id=protocol.validation_id))


def import_protocol(payload, prepared):
    """Reconstruct against current prepared data; caller must stage and approve."""
    if len(payload)>20_000_000:
        raise ValueError('Protocol payload too large')
    data=json.loads(payload)
    if data.get('schema')!='xtrust-protocol-export-v1':
        raise ValueError('Unsupported protocol schema')
    split=LockedProtocol.from_prepared(prepared)
    if _canonical(data['split'])!=split.split_json or data['split_id']!=split.split_id:
        raise ValueError('Imported split mismatch')
    result=split.with_validation(data['validation']['plan'])
    if _canonical(data['validation'])!=result.validation_json or data['validation_id']!=result.validation_id:
        raise ValueError('Imported validation mismatch')
    return result


def save_protocol(protocol, directory):
    """Atomically archive a data-only snapshot, never an approval credential."""
    from pathlib import Path
    import os
    import tempfile
    payload = export_protocol(protocol)
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    path = root / (protocol.validation_id + '.json')
    fd, temp = tempfile.mkstemp(dir=root, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    return path


def load_protocol(path, prepared):
    """Restore a validated snapshot; explicit registry approval still required."""
    with open(path, encoding='utf-8') as stream:
        return import_protocol(stream.read(20_000_001), prepared)
