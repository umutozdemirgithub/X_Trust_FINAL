from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared,transform
from xtrust.science.model_training import refit_fold

def test_explicit_order_fold_replay():
    rows=[[['low','high','mid'][i%3],str(i),str(i)] for i in range(12)]
    a=prepare(rows,['a','y','b'],'0'*64,1,-1,'ordered',60,20,42,False,[{'column':0,'method':'ordinal','order':['low','mid','high']}])
    e=from_prepared(a)
    assert e['payload']['steps'][0]['categories']==['low','mid','high']
    assert transform(e,['a','y','b'],[['high','0','0'],['new','0','0']])[1]==[['2','0','0'],['-1','0','0']]
    f=refit_fold(rows,a.manifest,{'train_ids':[1,2],'validation_ids':[3,4]})
    assert from_prepared(f)['payload']['steps'][0]['categories']==['low','high']

def test_onehot_missing_unknown_and_fold_schema():
    rows=[[v,str(i),str(i)] for i,v in enumerate(['a','b','a','b','a','b','a','b','','new','a','b'])]
    a=prepare(rows,['a','y','b'],'0'*64,1,-1,'ordered',60,20,42,False,[{'column':0,'method':'onehot'}])
    e=from_prepared(a)
    assert e['payload']['steps'][0]['categories']==['a','b']
    assert transform(e,['a','y','b'],[['','0','0'],['new','0','0']])[1]==[['0','0','1','0','0','0'],['0','0','0','1','0','0']]
    f=refit_fold(rows,a.manifest,{'train_ids':[1,3,5],'validation_ids':[2,4]})
    assert from_prepared(f)['payload']['steps'][0]['categories']==['a']
    for part in f.partitions.values():
        if not part: continue
        assert transform(from_prepared(f),['a','y','b'],[rows[i-1] for i,_ in part])[1]==[r for _,r in part]
