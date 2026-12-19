import pytest
from xtrust.application.sequence_training import run_csv_sequence

def test_csv_roles_and_order():
    rows=[('2026-01-01','1','2'),('2026-01-01','2','3')]
    with pytest.raises(ValueError,match='distinct'): run_csv_sequence(rows,['t','x','y'],'regression',2,[2],0,-1,{})
    with pytest.raises(ValueError,match='increasing'): run_csv_sequence(rows,['t','x','y'],'regression',2,[1],0,-1,{})

def test_csv_train():
    pytest.importorskip('torch')
    from datetime import datetime,timedelta
    rows=[((datetime(2026,1,1)+timedelta(hours=i)).isoformat(),str(i),str(i%7)) for i in range(150)]
    r=run_csv_sequence(rows,['t','x','y'],'regression',2,[1],0,-1,{'epochs':1})
    assert r['manifest']['features']==['x']
    assert len(r['folds'][0]['predictions'])==22


def test_csv_arena():
    pytest.importorskip('torch')
    from datetime import datetime,timedelta
    rows=[((datetime(2026,1,1)+timedelta(hours=i)).isoformat(),str(i),str(i%7)) for i in range(150)]
    r=run_csv_sequence(rows,['t','x','y'],'regression',2,[1],0,-1,{'epochs':1},arena=True)
    assert r['manifest']['features']==['x']
    assert set(r['folds'][0]['metrics'])=={'cnn','dnn','linear','random_forest'}
    assert len(r['folds'][0]['target_indices'])==22

@pytest.mark.parametrize('train,val', [(0,20),(90,10),(60,0),(60.5,20)])
def test_invalid_split(train,val):
    with pytest.raises(ValueError,match='split'):
        run_csv_sequence([],[], 'regression',0,[1],2,-1,{},train_pct=train,val_pct=val)

def test_custom_split():
    pytest.importorskip('torch')
    from datetime import datetime,timedelta
    rows=[((datetime(2026,1,1)+timedelta(hours=i)).isoformat(),str(i),str(i%7)) for i in range(200)]
    r=run_csv_sequence(rows,['t','x','y'],'regression',2,[1],0,-1,{'epochs':1},seed=17,train_pct=50,val_pct=25)
    assert r['manifest']['boundaries']==[[100,150,200]]
    assert r['manifest']['seed']==17
    assert r['manifest']['split']=='50/25/25 raw rows'

@pytest.mark.parametrize("target,features,group", [(True,[1],-1),(2,[1,1],-1),(2,[1],-2),(2,[1.0],-1)])
def test_invalid_role_indices(target,features,group):
    with pytest.raises(ValueError):
        run_csv_sequence([],['t','x','y'],'regression',target,features,0,group,{})
