import pytest
from xtrust.application.data_roles import DataRoleRegistry
from xtrust.application.workflow import Workflow


def registry(group=-1, timestamp=-1):
    r = DataRoleRegistry(Workflow())
    r.publish_draft('d', ['y','z','x','id','time','group'], 0, [1,2], timestamp, group, 3)
    return r


def test_multi_snapshot_and_identity():
    r = registry()
    a = r.publish_multi('d',['x'],['y','z'])
    assert a.identity == r.publish_multi('d',['x'],['y','z']).identity
    assert a.identity != r.current.identity
    assert a.excluded == (4,5)
    r.clear()
    assert r.multi_current is None


@pytest.mark.parametrize('features,targets', [(['id'],['y','z']),(['x'],['y','x']),(['x'],['y','y']),(['x'],['y']),([],['y','z']),(['unknown'],['y','z'])])
def test_invalid(features,targets):
    r = registry()
    with pytest.raises(ValueError):
        r.publish_multi('d',features,targets)
    assert r.multi_current is None


@pytest.mark.parametrize('group,timestamp', [(5,-1),(-1,4)])
def test_no_random_holdout_for_structured_data(group,timestamp):
    with pytest.raises(ValueError):
        registry(group,timestamp).publish_multi('d',['x'],['y','z'])


def test_single_role_change_revokes_multi():
    r = registry()
    r.publish_multi('d',['x'],['y','z'])
    r.publish_draft('d',r.current.columns,0,[2],identifier=3)
    assert r.multi_current is None
