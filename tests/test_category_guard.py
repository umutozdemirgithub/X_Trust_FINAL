import json
import pytest
from xtrust.science.category_guard import fit_category_guard

TRAIN=[{'x':'a'},{'x':'a'},{'x':'b'},{'x':None}]

def test_status_and_drift():
    g=fit_category_guard(TRAIN,['x'],min_count=2)
    a=g.audit([{'x':'a'},{'x':'b'},{'x':None},{'x':'new'}])['x']
    assert [s for s,k in a['statuses']]==['known','rare','missing','unknown']
    assert a['unknown_rate']==a['missing_rate']==.25
    assert a['total_variation']==.25

def test_frozen():
    g=fit_category_guard(TRAIN,['x'])
    before=json.dumps(g.provenance())
    g.audit([{'x':'new'}]*10)
    assert json.dumps(g.provenance())==before
    assert g.audit(TRAIN)['x']['total_variation']==0

@pytest.mark.parametrize('policy',['fallback','other'])
def test_routing(policy):
    g=fit_category_guard(TRAIN,['x'],policy=policy)
    assert g.audit([{'x':'new'}])['x']['routing']==[policy]

def test_reject():
    with pytest.raises(ValueError,match='Unknown category'):
        fit_category_guard(TRAIN,['x'],policy='reject').audit([{'x':'new'}])

def test_schema():
    with pytest.raises(ValueError):
        fit_category_guard(TRAIN,['x']).audit([{'y':'a'}])

@pytest.mark.parametrize('kwargs',[{'min_count':0},{'policy':'bad'},{'min_count':True}])
def test_invalid(kwargs):
    with pytest.raises(ValueError):
        fit_category_guard(TRAIN,['x'],**kwargs)
