import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared, transform
from xtrust.science.model_training import refit_fold

ROWS=[[f'cat{i}',str(i),str(i%3)] for i in range(20)]
COLS=['a','y','b']

def make(rows=ROWS, mode='random', group=-1):
    return prepare(rows,COLS,'0'*64,1,group,mode,60,20,42,False,[{'column':0,'method':'target_encoding','smoothing':0}])

def test_oof_and_holdout_replay():
    a=make(); e=from_prepared(a)
    for i,row in a.partitions['train']:
        assert transform(e,COLS,[ROWS[i-1]])[1][0][0]==ROWS[i-1][1]
    assert any(float(row[0])!=float(ROWS[i-1][1]) for i,row in a.partitions['train'])
    changed=[r.copy() for r in ROWS]
    for key in ('validation','test'):
        for i,row in a.partitions[key]:changed[i-1][1]='99999'
        if a.partitions[key]:
            assert transform(e,COLS,[ROWS[i-1] for i,_ in a.partitions[key]])[1]==[r for _,r in a.partitions[key]]
    assert from_prepared(make(changed))==e

@pytest.mark.parametrize('mode,group',[('ordered',-1),('random',2)])
def test_unsafe_protocol_rejected(mode,group):
    with pytest.raises(ValueError,match='Target encoding requires IID'):
        make(mode=mode,group=group)
