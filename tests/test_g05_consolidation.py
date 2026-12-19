from types import SimpleNamespace
import pytest
from test_model_training import load
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import save_fitted, load_fitted, transform, digest
from xtrust.science.model_training import run_experiment
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.application.preprocessing import plan_validation

@pytest.mark.parametrize('method', ['winsorize','clip_mad','clip_zscore','robust_mad','robust_iqr'])
def test_approved_locked_training_and_disk_replay(method,tmp_path):
    rows, base = load('regression')
    cols=base.manifest['source_columns']
    p=prepare(rows,cols,'a'*64,3,-1,'random',70,15,42,False,[{'column':0,'method':'median'},{'column':0,'method':method}])
    roles=SimpleNamespace(identity='roles',dataset_id=p.manifest['source_sha256'])
    p.manifest['role_identity']=roles.identity
    lock=LockedProtocol.from_prepared(p)
    registry=PipelineRegistry()
    registry.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest['pipeline_spec'])
    registry.approve(p,roles);registry.require(p,roles)
    plan=plan_validation(rows,p,'kfold',3,42)
    lock=lock.with_validation(plan)
    result=run_experiment(rows,p,'regression','ridge','kfold',3,42,0,1,lock)
    assert result['validation_id']==lock.validation_id
    assert not result['outer_test_used'] and not result['outer_validation_used']
    assert len(result['folds'])==3
    path=tmp_path/'fitted.json';save_fitted(p,path);e=load_fitted(path)
    for part in p.partitions.values():
        assert transform(e,cols,[rows[i-1] for i,_ in part])[1]==[r for _,r in part]
    e['payload']['steps'][-1]['column']=cols[3]
    e['sha256']=digest(e['payload'])
    with pytest.raises(ValueError):transform(e,cols,rows[:1])
