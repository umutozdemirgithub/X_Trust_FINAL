import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared,transform,digest

ROWS=[['1','2','1'],['2','4','2'],['3','','3'],['','8','4'],['5','10','5'],['6','12','6'],['7','','7'],['','16','8'],['9','18','9'],['10','20','10']]
STEP={'column':0,'method':'iterative','predictors':[1]}
def make(rows=ROWS,step=STEP):
    return prepare(rows,['a','b','y'],'0'*64,2,-1,'ordered',60,20,42,False,[step])
def test_replay():
    d=make(); e=from_prepared(d)
    for part in d.partitions.values():
        assert transform(e,['a','b','y'],[ROWS[i-1] for i,_ in part])[1]==[r for _,r in part]
    assert transform(e,['a','b'],[['','14']])[1][0][0]
def test_holdout_isolation():
    rows=[r.copy() for r in ROWS]; rows[-1][1]='99999'
    assert make().fit_assets==make(rows).fit_assets
@pytest.mark.parametrize('pred',[[2],[0],[1,1],[]])
def test_roles(pred):
    with pytest.raises(ValueError):make(step={**STEP,'predictors':pred})
def test_tamper():
    e=from_prepared(make());e['payload']['steps'][0]['model']['scale'][0]=0;e['sha256']=digest(e['payload'])
    with pytest.raises(ValueError):transform(e,['a','b'],[['','14']])

def test_fold_isolation():
    from xtrust.science.model_training import refit_fold
    d=make(); fold={'train_ids':[1,2,3,4], 'validation_ids':[5,6]}
    a=refit_fold(ROWS,d.manifest,fold)
    rows=[r.copy() for r in ROWS]; rows[4][1]='999'; rows[9][1]='9999'
    b=refit_fold(rows,d.manifest,fold)
    assert a.fit_assets==b.fit_assets
