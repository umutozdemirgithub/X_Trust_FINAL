import datetime
import pytest
from xtrust.science.preprocessing import prepare
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol
from xtrust.science.model_training import run_experiment

@pytest.mark.parametrize('mode,task,model,gap', [('stratified_group','classification','logistic',0),('sliding','regression','linear',2)])
def test_advanced_training(mode,task,model,gap):
    temporal=mode=='sliding'
    rows=[[str(i),str(i%3), (datetime.date(2024,1,1)+datetime.timedelta(days=i)).isoformat() if temporal else str(i//4),str(2*i+5) if temporal else str(i%2)] for i in range(120)]
    p=prepare(rows,['x','z','protected','y'],'a'*64,3,-1 if temporal else 2,'chronological' if temporal else 'random',70,15,42,False,[{'column':0,'method':'standard'}],2 if temporal else -1)
    plan=plan_validation(rows,p,mode,3,42,2 if temporal else -1,gap)
    lock=LockedProtocol.from_prepared(p).with_validation(plan)
    result=run_experiment(rows,p,task,model,mode,3,42,gap,1,lock)
    assert result['validation_id']==lock.validation_id
    assert not result['outer_test_used'] and not result['outer_validation_used']
    for f,expected in zip(result['folds'],plan['folds']):
        assert set(f['train_ids'])==set(expected['train_ids'])
        assert set(f['evaluation_ids'])==set(expected['validation_ids'])
        assert 'protected' not in f['features']
        if temporal: assert max(f['train_ids'])+gap<min(f['evaluation_ids'])
        else: assert not {rows[i-1][2] for i in f['train_ids']}&{rows[i-1][2] for i in f['evaluation_ids']}
