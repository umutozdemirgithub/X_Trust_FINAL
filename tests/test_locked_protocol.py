import copy
import json
from types import SimpleNamespace
import pytest
from xtrust.application.locked_protocol import LockedProtocol


def prepared():
    return SimpleNamespace(manifest=dict(source_rows=6, source_sha256='a'*64, seed=42), partitions=dict(train=[(1, []),(2, []),(3, [])], validation=[(4, [])], test=[(5, []),(6, [])]))


def plan(lock):
    return dict(source_sha256='a'*64, split_id=lock.split_id, outer_holdout_used=False, folds=[dict(train_ids=[1,2], validation_ids=[3])])


def test_identity_and_immutable_snapshot():
    p=prepared(); a=LockedProtocol.from_prepared(p)
    assert a==LockedProtocol.from_prepared(p)
    p.manifest['seed']=43
    assert a.split_id!=LockedProtocol.from_prepared(p).split_id
    assert json.loads(a.split_json)['config']['seed']==42


def test_validation_identity():
    a=LockedProtocol.from_prepared(prepared()); p=plan(a)
    b=a.with_validation(p)
    assert b.validation_id==a.with_validation(copy.deepcopy(p)).validation_id
    p['folds'][0]['validation_ids']=[2]
    assert json.loads(b.validation_json)['plan']['folds'][0]['validation_ids']==[3]


@pytest.mark.parametrize('ids', [[1], [4], [5], [3,3], []])
def test_invalid_fold(ids):
    a=LockedProtocol.from_prepared(prepared()); p=plan(a); p['folds'][0]['validation_ids']=ids
    with pytest.raises(ValueError): a.with_validation(p)


def test_outer_overlap():
    p=prepared(); p.partitions['test']=[(1, [])]
    with pytest.raises(ValueError): LockedProtocol.from_prepared(p)


@pytest.mark.parametrize('key,value', [('source_sha256','b'*64),('split_id','bad'),('outer_holdout_used',True)])
def test_wrong_provenance(key,value):
    a=LockedProtocol.from_prepared(prepared()); p=plan(a); p[key]=value
    with pytest.raises(ValueError): a.with_validation(p)


def test_exported_identity_roundtrip():
    a=LockedProtocol.from_prepared(prepared()); p=plan(a)
    p['validation_id']=a.with_validation(p).validation_id
    assert a.with_validation(p).validation_id==p['validation_id']
