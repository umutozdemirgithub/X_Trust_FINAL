import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared, transform

ROWS=[[str(i%2),str(i),str(i)] for i in range(1,11)]
def make(rows, policy='fallback'):
    return prepare(rows,['a','y','b'],'0'*64,1,-1,'ordered',60,20,42,False,[{'column':0,'method':'frequency','unknown_policy':policy}])

def test_reject_holdout():
    rows=[r.copy() for r in ROWS]; rows[-1][0]='unseen'
    with pytest.raises(ValueError,match='Unknown category'): make(rows,'reject')

def test_reject_replay():
    fitted=from_prepared(make(ROWS,'reject'))
    with pytest.raises(ValueError,match='Unknown category'): transform(fitted,['a','y','b'],[['unseen','1','1']])

def test_fallback_frozen():
    rows=[r.copy() for r in ROWS]; rows[-1][0]='unseen'
    fitted=from_prepared(make(rows))
    assert fitted==from_prepared(make(ROWS))
    assert float(transform(fitted,['a','y','b'],[['unseen','1','1']])[1][0][0])==0

def test_invalid_policy():
    with pytest.raises(ValueError,match='Invalid unknown policy'): make(ROWS,'invalid')
