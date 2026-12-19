import pytest
from test_model_training import load
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol
from xtrust.science.nested_training import run_nested

@pytest.mark.parametrize('task,name,grid',[('regression','ridge',[{'alpha':.1},{'alpha':10}]),('classification','logistic',[{'C':.1},{'C':10}])])
def test_nested(task,name,grid):
    rows,p=load(task)
    plan=plan_validation(rows,p,'nested',3,42)
    lock=LockedProtocol.from_prepared(p).with_validation(plan)
    r=run_nested(rows,p,task,name,grid,lock,3,42)
    assert len(r['folds'])==3 and not r['outer_test_used']
    holdout={i for part in ('validation','test') for i,_ in p.partitions[part]}
    for f in r['folds']:
        assert not holdout.intersection(f['train_ids']+f['evaluation_ids'])
        assert f['selected']==r['candidates'][f['inner_scores'].index(min(f['inner_scores']))]
    mutated=[row.copy() for row in rows]
    for i in holdout: mutated[i-1]=['invalid']*len(mutated[i-1])
    assert run_nested(mutated,p,task,name,grid,lock,3,42)==r


def test_archive(tmp_path):
    from xtrust.application.locked_protocol import save_protocol,load_protocol,ProtocolRegistry
    from xtrust.application.workflow import Workflow
    rows,p=load('regression')
    p.manifest['role_identity']='role'
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'nested',3,42))
    path=save_protocol(lock,tmp_path)
    w=Workflow(); w.update_roles('role'); registry=ProtocolRegistry(w)
    registry.stage(load_protocol(path,p))
    with pytest.raises(ValueError): registry.require(p.manifest['source_sha256'],'role')
    registry.approve(lock.validation_id)
    assert registry.require(p.manifest['source_sha256'],'role')==lock

@pytest.mark.parametrize('task,name,param',[('regression','ridge',{'alpha':1}),('classification','logistic',{'C':1})])
def test_nested_central_engine(task,name,param):
    from xtrust.science.model_training import run_experiment
    rows,p=load(task)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'nested',3,42))
    r=run_experiment(rows,p,task,name,'nested',3,42,0,param,lock)
    assert r['validation_id']==lock.validation_id and not r['outer_test_used']
    assert len(r['nested_search']['folds'])==len(r['folds'])==3
    assert r['configured_parameters'] is None
    with pytest.raises(ValueError): run_experiment(rows,p,task,name,'nested',3,42,0,param)
