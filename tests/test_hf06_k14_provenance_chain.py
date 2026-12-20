import pytest
from xtrust.application.provenance_chain import require_training_approval
from xtrust.application.candidate_registry import digest


def approval(reason='reviewed'):
    body = dict(schema='xtrust-workflow-audit-v1', assessment_id='a', reason=reason)
    return dict(body, receipt_sha256=digest(body))


def receipt(a):
    p = dict(result=dict(scientific_audit_approval=a))
    return dict(payload=p, sha256=digest(p))


def test_binding():
    a = approval()
    assert require_training_approval(receipt(a), a) == a


def test_changed():
    with pytest.raises(ValueError, match='changed'):
        require_training_approval(receipt(approval()), approval('new'))


def test_tampered():
    a = approval(); a['reason'] = 'tampered'
    with pytest.raises(ValueError, match='digest'):
        require_training_approval(receipt(a), a)


def test_missing():
    with pytest.raises(ValueError, match='required'):
        require_training_approval(receipt(None), approval())
