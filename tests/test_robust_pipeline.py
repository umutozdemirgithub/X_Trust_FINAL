import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.fitted_pipeline import from_prepared, transform
from xtrust.science.model_training import refit_fold
ROWS=[[str(i),str(i*2)] for i in range(1,11)]
@pytest.mark.parametrize('method,params',[('winsorize',{'lower_quantile':.2,'upper_quantile':.8}),('clip_mad',{}),('clip_zscore',{}),('robust_mad',{}),('robust_iqr',{'quantile_range':[.2,.8]})])
def test_pipeline(method,params):
    def make(rows):return prepare(rows,['a','y'],'0'*64,1,-1,'ordered',60,20,42,False,[{'column':0,'method':method,**params}])
    a=make(ROWS); changed=[r.copy() for r in ROWS];changed[-1][0]='999999';b=make(changed)
    e=from_prepared(a);assert e==from_prepared(b)
    for part in a.partitions.values():
        assert transform(e,['a','y'],[ROWS[i-1] for i,_ in part])[1]==[r for _,r in part]
    fold={'train_ids':[1,2,3,4],'validation_ids':[5,6]}
    c=refit_fold(ROWS,a.manifest,fold);changed[4][0]='9999';d=refit_fold(changed,a.manifest,fold)
    assert from_prepared(c)==from_prepared(d)
    assert not c.partitions['test']
