"""Integrity-checked validation receipts; never deserialize executable estimators."""
import json
from pathlib import Path
from copy import deepcopy
from xtrust.application.candidate_registry import digest
from xtrust.application.training_studio import prepare_queue
from xtrust.domain.locked_protocol import training_plan


def make_receipt(result, prepared, roles, registry, protocol):
    config = result['configuration']
    if config != prepare_queue(prepared, roles, registry, protocol, config['task'], config['requests']):
        raise ValueError('Stale training configuration')
    if result['configuration_sha256'] != digest(config) or result['outer_test_used'] or result['outer_validation_used']:
        raise ValueError('Invalid training scope')
    plan = config['plan']
    locked = training_plan(protocol, prepared, plan['mode'], plan['k'], plan['seed'], plan['gap'])
    expected = digest([(sorted(f['train_ids']), sorted(f['validation_ids'])) for f in locked['folds']])
    if result['membership_sha256'] != expected:
        raise ValueError('Receipt locked fold membership mismatch')
    if len(result['results']) != len(config['requests']) or result['telemetry'][-1]['state'] != 'COMPLETE':
        raise ValueError('Incomplete training queue')
    for request, run in zip(config['requests'], result['results']):
        if (run['model'] != request['name'] or run['parameter'] != request['params']
                or run['source_sha256'] != config['source'] or run['task'] != config['task']
                or run['split_id'] != protocol.split_id or run['validation_id'] != protocol.validation_id
                or run['outer_test_used'] or run['outer_validation_used']
                or digest([(sorted(f['train_ids']), sorted(f['evaluation_ids'])) for f in run['folds']]) != result['membership_sha256']):
            raise ValueError('Training experiment mismatch')
    if 'scientific_audit_approval' in result:
        from xtrust.application.provenance_chain import verify_approval
        verify_approval(result['scientific_audit_approval'])
    payload = dict(schema='xtrust-training-receipt-v1', scope='validation_only', executable_model=False,
                   result=deepcopy(result))
    return dict(payload=payload, sha256=digest(payload))


def verify_receipt(receipt, prepared, roles, registry, protocol):
    if receipt['sha256'] != digest(receipt['payload']):
        raise ValueError('Receipt digest mismatch')
    if receipt != make_receipt(receipt['payload']['result'], prepared, roles, registry, protocol):
        raise ValueError('Invalid receipt')
    return deepcopy(receipt['payload']['result'])


def export_receipt(path, receipt, *context):
    verify_receipt(receipt, *context)
    data = json.dumps(receipt, ensure_ascii=False, allow_nan=False, sort_keys=True)
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(data)


def load_receipt(path, *context):
    with Path(path).open(encoding='utf-8') as stream:
        receipt = json.load(stream)
    return verify_receipt(receipt, *context)
