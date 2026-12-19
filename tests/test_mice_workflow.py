import numpy as np
import pytest
from types import SimpleNamespace
from xtrust.application.mice_workflow import evaluate_approved
from xtrust.domain.locked_protocol import LockedProtocol


def test_approved_mice_workflow():
    rng=np.random.default_rng(12); x=rng.normal(size=(80,3)); y=x.sum(axis=1); x[::5,0]=np.nan
    p=SimpleNamespace(manifest=dict(source_rows=80,source_sha256='a'*64,role_identity='role'),partitions={k:[(i,[]) for i in ids] for k,ids in [('train',range(1,61)),('validation',range(61,71)),('test',range(71,81))]})
    lock=LockedProtocol.from_prepared(p); lock=lock.with_validation(dict(source_sha256='a'*64,split_id=lock.split_id,outer_holdout_used=False,folds=[dict(train_ids=list(range(1,41)),validation_ids=list(range(41,61)))]))
    registry=SimpleNamespace(require=lambda *args:lock)
    a=evaluate_approved(registry,p,x,y,['a','b','c'],m=3,sweeps=2)
    assert a['coefficient_names']==['intercept','a','b','c']
    assert a['provenance']['configuration']['protocol_id']==lock.validation_id
    x[60:]*=100; y[60:]=np.nan
    b=evaluate_approved(registry,p,x,y,['a','b','c'],m=3,sweeps=2)
    assert a['result_sha256']==b['result_sha256']
    p.manifest['seed']=43
    with pytest.raises(ValueError): evaluate_approved(registry,p,x,y,['a','b','c'])
