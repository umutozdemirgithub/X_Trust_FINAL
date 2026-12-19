from dataclasses import replace
import pytest
from xtrust.application.data_roles import DataRoles, DataRoleRegistry
from xtrust.application.workflow import Workflow, CHANNELS


def test_role_change_invalidates_all_channels():
    w = Workflow()
    r = DataRoleRegistry(w)
    a = DataRoles('d', ('y', 'x'), 0, (1,))
    assert r.publish(a, 'd')
    for c in CHANNELS:
        w.start(c)
        w.complete(c)
    assert not r.publish(a, 'd')
    assert all(w.current(c) for c in CHANNELS)
    assert r.publish(replace(a, target=1, features=(0,)), 'd')
    assert set(w.snapshot().values()) == {'STALE'}


def test_clear_during_run():
    w = Workflow()
    r = DataRoleRegistry(w)
    r.publish(DataRoles('d', ('y', 'x'), 0, (1,)), 'd')
    w.start('cnn')
    assert r.clear()
    w.complete('cnn')
    assert w.status('cnn') == 'STALE'
    assert r.current is None
    assert not r.clear()


def test_wrong_dataset_revokes_roles():
    w = Workflow()
    r = DataRoleRegistry(w)
    a = DataRoles('d', ('y', 'x'), 0, (1,))
    r.publish(a, 'd')
    with pytest.raises(ValueError):
        r.publish(a, 'other')
    assert r.current is None
    assert w.role_identity is None


def test_draft_publication_and_invalid_revocation():
    w = Workflow()
    r = DataRoleRegistry(w)
    assert r.publish_draft('d', ['y','x','time','id','unused'], 0, [1], 2, -1, 3)
    assert r.current.excluded == (4,)
    assert not r.publish_draft('d', ['y','x','time','id','unused'], 0, [1], 2, -1, 3)
    w.start('cnn')
    assert r.publish_draft('d', ['y','x','time','id','unused'], 0, [0], 2, -1, 3)
    w.complete('cnn')
    assert w.status('cnn') == 'STALE'
    assert r.current is None

@pytest.mark.parametrize('args', [('other',0,[1],2,-1), ('d',1,[0],2,-1), ('d',0,[3],2,-1), ('d',0,[1],-1,-1), ('d',0,[],2,-1)])
def test_cnn_rejects_conflicting_roles(args):
    r = DataRoleRegistry(Workflow())
    r.publish_draft('d', ['y','x','time','id'], 0, [1], 2, -1, 3)
    with pytest.raises(ValueError):
        r.require_cnn(*args)


def test_cnn_requires_current_snapshot_and_allows_subset():
    r = DataRoleRegistry(Workflow())
    with pytest.raises(ValueError):
        r.require_cnn('d',0,[1],3,-1)
    r.publish_draft('d', ['y','x','z','time'], 0, [1,2], 3)
    assert r.require_cnn('d',0,[2],3,-1) is r.current
    r.clear()
    with pytest.raises(ValueError):
        r.require_cnn('d',0,[1],3,-1)

@pytest.mark.parametrize('excluded,steps,valid', [([3,4,2],[],True),([3,2],[],False),([3,4,2],[{'column':1,'method':'drop'}],False),([3,4,2],[{'column':1,'method':'knn','predictor':3}],False),([3,4,2],[{'column':3,'method':'median'}],False),([3,2],[{'column':4,'method':'drop'}],True)])
def test_preprocessing_role_gate(excluded,steps,valid):
    r = DataRoleRegistry(Workflow())
    r.publish_draft('d',['y','x','time','id','unused'],0,[1],2,-1,3)
    args = ('d',0,-1,2,3,excluded,steps,'random')
    if valid:
        assert r.require_preprocessing(*args) is r.current
    else:
        with pytest.raises(ValueError):
            r.require_preprocessing(*args)

@pytest.mark.parametrize('change', [None, 'identity', 'dataset', 'target', 'excluded', 'schema'])
def test_fitted_model_role_gate(change):
    r = DataRoleRegistry(Workflow())
    r.publish_draft('d', ['y','x','id'], 0, [1], identifier=2)
    identity = r.current.identity
    m = dict(source_sha256='d', source_columns=['y','x','id'], target='y',
             group_column=None, timestamp_column=None, identifier_column='id',
             excluded_features=[2], pipeline_spec=[], split_mode='random')
    if change == 'identity': identity = 'old'
    if change == 'dataset': m['source_sha256'] = 'other'
    if change == 'target': m['target'] = 'x'
    if change == 'excluded': m['excluded_features'] = []
    if change == 'schema': m['source_columns'] = ['x','y','id']
    if change is None:
        assert r.require_model('d', m, identity) is r.current
    else:
        with pytest.raises(ValueError): r.require_model('d', m, identity)
