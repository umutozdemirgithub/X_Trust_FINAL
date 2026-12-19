import json
import pytest
from test_model_training import load
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol, training_plan, export_protocol, import_protocol
from xtrust.science.model_training import run_experiment

@pytest.mark.parametrize('mode',['repeated','monte_carlo','loo'])
def test_engine(mode):
    rows,p=load('regression')
    plan=plan_validation(rows,p,mode,3,42)
    lock=LockedProtocol.from_prepared(p).with_validation(plan)
    r=run_experiment(rows,p,'regression','linear',mode,3,42,0,1,lock)
    assert len(r['folds'])==len(plan['folds'])
    assert all(set(a['evaluation_ids'])==set(b['validation_ids']) for a,b in zip(r['folds'],plan['folds']))
    assert r['validation_id']==lock.validation_id

def test_portable_snapshot():
    rows,p=load('regression'); lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    payload=export_protocol(lock)
    assert import_protocol(payload,p)==lock
    d=json.loads(payload); d['validation_id']='wrong'
    with pytest.raises(ValueError): import_protocol(json.dumps(d),p)
