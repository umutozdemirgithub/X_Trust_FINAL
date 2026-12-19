import pytest
from test_locked_protocol import prepared, plan
from xtrust.application.locked_protocol import LockedProtocol, ProtocolRegistry
from xtrust.application.workflow import Workflow


def setup(seed=42):
    w = Workflow(); w.update_roles('role')
    p = prepared(); p.manifest.update(role_identity='role', seed=seed)
    a = LockedProtocol.from_prepared(p)
    return w, a.with_validation(plan(a))


def test_explicit_approval():
    w,p = setup(); r = ProtocolRegistry(w); r.stage(p)
    with pytest.raises(ValueError): r.require('a'*64,'role')
    with pytest.raises(ValueError): r.approve('wrong')
    r.approve(p.validation_id)
    assert r.require('a'*64,'role') == p


def test_changed_draft_invalidates_active_run():
    w,p = setup(); r = ProtocolRegistry(w); r.approve(r.stage(p))
    w.start('model'); _,q = setup(43); r.stage(q); w.complete('model')
    assert w.status('model') == 'STALE'
    with pytest.raises(ValueError): r.require('a'*64,'role')
    r.approve(q.validation_id); assert r.history == (p,q)


def test_role_change_revokes_authorization():
    w,p = setup(); r = ProtocolRegistry(w); r.approve(r.stage(p)); w.update_roles('other')
    with pytest.raises(ValueError): r.require('a'*64,'role')
    with pytest.raises(ValueError): r.approve(p.validation_id)


def test_revoke_and_dataset_mismatch():
    w,p = setup(); r = ProtocolRegistry(w); r.approve(r.stage(p))
    with pytest.raises(ValueError): r.require('b'*64,'role')
    r.revoke(); assert r.history == (p,)
    with pytest.raises(ValueError): r.require('a'*64,'role')


def test_reset_revokes():
    w,p = setup(); r = ProtocolRegistry(w); r.approve(r.stage(p)); w.reset()
    with pytest.raises(ValueError): r.require('a'*64,'role')


def test_approval_preserves_protocol_inputs():
    w,p = setup(); r = ProtocolRegistry(w)
    for channel in ('prep','validation','model'):
        w.start(channel); w.complete(channel)
    r.approve(r.stage(p))
    assert w.current('prep') and w.current('validation')
    assert w.status('model') == 'STALE'


@pytest.mark.parametrize('channel', ['prep','validation'])
def test_input_change_revokes_protocol(channel):
    w,p = setup(); r = ProtocolRegistry(w); r.approve(r.stage(p))
    w.update(channel, 'changed')
    with pytest.raises(ValueError): r.require('a'*64,'role')
