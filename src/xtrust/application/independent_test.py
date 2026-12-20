"""One-shot local holdout evaluation; reservation survives failures and restarts."""
import json
import os
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error
from xtrust.application.candidate_registry import digest
from xtrust.application.final_model import fit_final, predict_transformed
from xtrust.application.training_receipt import verify_receipt
from xtrust.science.model_training import _matrix


def evaluate_once(records, prepared, roles, registry, protocol, receipt, index, *, ledger, require_audit, confirmed=False, allow_training_data=False):
    if confirmed is not True:
        raise ValueError('Explicit final test confirmation required')
    approval = require_audit()
    require_open_holdout(ledger, roles.dataset_id)
    result = verify_receipt(receipt, prepared, roles, registry, protocol)
    if 'scientific_audit_approval' in result:
        from xtrust.application.provenance_chain import require_training_approval
        require_training_approval(receipt, approval)
    artifact = fit_final(records, prepared, roles, registry, protocol, receipt, index, allow_training_data=allow_training_data)
    require_audit()
    # Dataset-wide key deliberately prevents bypass by changing split or candidate.
    source = roles.dataset_id
    directory = Path(ledger)
    directory.mkdir(parents=True, exist_ok=True)
    key = digest({'dataset': source})
    reservation = directory / (key + '.reserved.json')
    identity = dict(source=source, split_id=protocol.split_id, validation_id=protocol.validation_id,
                    receipt_sha256=receipt['sha256'], model_sha256=artifact['sha256'], candidate=index,
                    utc=datetime.now(timezone.utc).isoformat())
    if 'scientific_audit_approval' in result:
        identity['scientific_audit_approval'] = result['scientific_audit_approval']
    try:
        with reservation.open('x', encoding='utf-8') as stream:
            json.dump(identity, stream, allow_nan=False); stream.flush(); os.fsync(stream.fileno())
    except FileExistsError as exc:
        raise ValueError('Independent test already reserved for this dataset') from exc
    task = result['configuration']['task']
    ids, x, y, features = _matrix(prepared, 'test', task)
    if sorted(ids) != sorted(json.loads(protocol.split_json)['partitions']['test']):
        raise ValueError('Test membership mismatch')
    p = predict_transformed(artifact, x, features, result['configuration']['pipeline_id'])
    if task == 'regression':
        metrics = {'MAE': float(mean_absolute_error(y,p)), 'RMSE': float(np.sqrt(mean_squared_error(y,p)))}
    else:
        metrics = {'Accuracy': float(accuracy_score(y,p)), 'Macro F1': float(f1_score(y,p,average='macro',zero_division=0))}
    require_audit()
    payload = dict(schema='xtrust-independent-test-v1', scope='final_only', **identity,
                   test_ids_sha256=digest(sorted(ids)), count=len(ids), metrics=metrics,
                   limitation='Local ledger only; prior exploratory exposure is not erased.')
    report = dict(payload=payload, sha256=digest(payload))
    with (directory / (key + '.result.json')).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, allow_nan=False); stream.flush(); os.fsync(stream.fileno())
    return report


def holdout_status(ledger, source):
    """Read only reservation metadata; never access test samples."""
    if not source:
        return 'UNAVAILABLE'
    key = digest({'dataset': source})
    directory = Path(ledger)
    if (directory / (key + '.result.json')).exists():
        return 'CONSUMED'
    if (directory / (key + '.reserved.json')).exists():
        return 'RESERVED'
    return 'AVAILABLE'


def require_open_holdout(ledger, source):
    status = holdout_status(ledger, source)
    if status != 'AVAILABLE':
        raise ValueError('Independent test already reserved or unavailable; model development locked: ' + status)
