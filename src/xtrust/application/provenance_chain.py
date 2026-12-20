"""Integrity linkage, not authentication or restoration of session approval."""
from xtrust.application.candidate_registry import digest


def verify_approval(approval):
    if not isinstance(approval, dict) or approval.get('schema') != 'xtrust-workflow-audit-v1':
        raise ValueError('Scientific approval receipt required')
    body = {k: v for k, v in approval.items() if k != 'receipt_sha256'}
    if approval.get('receipt_sha256') != digest(body):
        raise ValueError('Scientific approval digest mismatch')
    return approval


def require_training_approval(receipt, current):
    verify_approval(current)
    if receipt.get('sha256') != digest(receipt['payload']):
        raise ValueError('Training receipt digest mismatch')
    recorded = verify_approval(receipt['payload']['result'].get('scientific_audit_approval'))
    if recorded != current:
        raise ValueError('Training scientific approval changed; retraining required')
    return recorded
