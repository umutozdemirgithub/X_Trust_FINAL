import pytest
from types import SimpleNamespace
from xtrust.science.preprocessing import prepare
from xtrust.science.model_training import run_experiment, refit_fold
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.science.fitted_pipeline import from_prepared

@pytest.mark.parametrize('method',['frequency','count','target_encoding','ordinal'])
def test_locked_encoding_training(method):
    rows=[[f'c{i%4}',str(i),str(i*2+1)] for i in range(40)]
    p=prepare(rows,['category','x','y'],'0'*64,2,-1,'random',60,20,42,False,[{'column':0,'method':method}])
    roles=SimpleNamespace(identity='roles',dataset_id='0'*64)
    p.manifest['role_identity']=roles.identity
    plan=plan_validation(rows,p,'kfold',3,42)
    lock=LockedProtocol.from_prepared(p).with_validation(plan)
    registry=PipelineRegistry(); registry.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest['pipeline_spec']);registry.approve(p,roles);registry.require(p,roles)
    fold=plan['folds'][0]; changed=[r.copy() for r in rows]
    for i in fold['validation_ids']: changed[i-1][2]='9999'
    assert from_prepared(refit_fold(rows,p.manifest,fold))==from_prepared(refit_fold(changed,p.manifest,fold))
    result=run_experiment(rows,p,'regression','ridge','kfold',3,42,0,1,lock)
    assert result['validation_id']==lock.validation_id
    assert len(result['folds'])==3
