import pytest
from test_preprocessing import run

def test_constant_fill_and_target_protection():
    rows=[(str(i),v,str(i)) for i,v in enumerate(['','a','b','','c','','d',''],1)]
    d=run(rows,[{'column':1,'method':'constant','value':'unknown'}])
    assert d.manifest['steps'][0]['fill']=='unknown'
    for part in d.partitions.values():
        for i,row in part:
            assert row[1]==(rows[i-1][1] or 'unknown')
            assert row[2]==rows[i-1][2]
    with pytest.raises(ValueError):run(rows,[{'column':2,'method':'constant','value':'unknown'}])

@pytest.mark.parametrize('value',[None,'',' ',12,'x'*257])
def test_invalid_constant(value):
    with pytest.raises(ValueError,match='Invalid constant'):
        run([(str(i),'',str(i)) for i in range(8)],[{'column':1,'method':'constant','value':value}])

def test_constant_fitted_replay():
    from xtrust.science.fitted_pipeline import from_prepared,transform
    rows=[(str(i),v,str(i)) for i,v in enumerate(['','a','b','','c','','d',''],1)]
    from xtrust.science.preprocessing import prepare
    d=prepare(rows,["id","x","y"],"0"*64,2,-1,"ordered",50,25,42,False,[{'column':1,'method':'constant','value':'unknown'}])
    envelope=from_prepared(d)
    for part in d.partitions.values():
        cols,values=transform(envelope,['id','x','y'],[rows[i-1] for i,_ in part])
        assert cols==d.columns and values==[r for _,r in part]

@pytest.mark.parametrize('fill',[None,'',' ',12,'x'*257])
def test_constant_replay_rejects_invalid_fill(fill):
    from xtrust.science.fitted_pipeline import from_prepared,transform,digest
    rows=[(str(i),'',str(i)) for i in range(8)]
    from xtrust.science.preprocessing import prepare
    d=prepare(rows,['id','x','y'],'0'*64,2,-1,'ordered',50,25,42,False,[{'column':1,'method':'constant','value':'unknown'}])
    envelope=from_prepared(d)
    envelope['payload']['steps'][0]['fill']=fill
    envelope['sha256']=digest(envelope['payload'])
    with pytest.raises(ValueError):
        transform(envelope,['id','x'],[('9','')])

def test_constant_replay_without_target():
    from xtrust.science.fitted_pipeline import from_prepared,transform
    rows=[(str(i),'',str(i)) for i in range(8)]
    from xtrust.science.preprocessing import prepare
    d=prepare(rows,['id','x','y'],'0'*64,2,-1,'ordered',50,25,42,False,[{'column':1,'method':'constant','value':'unknown'}])
    cols,values=transform(from_prepared(d),d.manifest['source_columns'][:2],[('9',' '),('10','known')])
    assert cols==d.columns[:2]
    assert values==[['9','unknown'],['10','known']]
