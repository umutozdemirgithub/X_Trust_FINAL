import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared,transform,digest

def make(steps,cols=None):
    rows=[(str(i),v,str(i)) for i,v in enumerate(['','a','b',' ','c','','d','e'],1)]
    return rows,prepare(rows,cols or ['id','x','y'],'0'*64,2,-1,'ordered',50,25,42,False,steps)

def test_indicator_replay():
    rows,d=make([{'column':1,'method':'missing_indicator'},{'column':1,'method':'constant','value':'unknown'}])
    e=from_prepared(d)
    for part in d.partitions.values():
        cols,values=transform(e,['id','x','y'],[rows[i-1] for i,_ in part])
        assert cols==d.columns and values==[r for _,r in part]
        assert all(r[-1]==str(int(not rows[i-1][1].strip())) for i,r in part)
    assert transform(e,['id','x'],[('9','')])[1]==[['9','unknown','1']]

@pytest.mark.parametrize('column',[1,2])
def test_reject_duplicate_or_target(column):
    with pytest.raises(ValueError):make([{'column':1,'method':'missing_indicator'},{'column':column,'method':'missing_indicator'}])

def test_collision():
    with pytest.raises(ValueError):make([{'column':1,'method':'missing_indicator'}],['x__missing_indicator','x','y'])

def test_tamper():
    _,d=make([{'column':1,'method':'missing_indicator'}]);e=from_prepared(d)
    e['payload']['steps'][0]['output_columns']=['fake'];e['sha256']=digest(e['payload'])
    with pytest.raises(ValueError):transform(e,['id','x'],[('9','')])
