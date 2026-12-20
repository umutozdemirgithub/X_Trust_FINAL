import csv
import numpy as np
import pytest
from types import SimpleNamespace
from xtrust.application.data_hub import profile_file
from xtrust.application.data_roles import DataRoles, DataRoleRegistry
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.model_training import run_mice_experiment as evaluate_bound
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.science.preprocessing import prepare


@pytest.mark.parametrize("method", [None, "standard", "minmax", "median"])
def test_bound(tmp_path, method):
    path=tmp_path/'data.csv'; rng=np.random.default_rng(42)
    x=rng.normal(size=(80,3)); y=x.sum(axis=1)+rng.normal(size=80)
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['a','b','c','y']); w.writerows([['' if i%5==0 else a,b,c,t] for i,((a,b,c),t) in enumerate(zip(x,y))])
    s=profile_file(str(path),retain_records=True)
    roles=DataRoles(s['sha256'],tuple(s['columns']),3,(0,1,2))
    rr=DataRoleRegistry(None); rr.current=roles
    p=prepare(s['records'],s['columns'],s['sha256'],3,-1,'ordered',75,12,42,False,[] if method is None else [{'column':1,'method':method}])
    p.manifest['role_identity']=roles.identity
    lock=LockedProtocol.from_prepared(p); ids=[i for i,_ in p.partitions['train']]
    lock=lock.with_validation(dict(source_sha256=s['sha256'],split_id=lock.split_id,outer_holdout_used=False,folds=[dict(train_ids=ids[:40],validation_ids=ids[40:])]))
    reg=SimpleNamespace(require=lambda *a:lock); pr=PipelineRegistry(); pr.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest["pipeline_spec"])
    with pytest.raises(ValueError): evaluate_bound(reg,pr,rr,p,path)
    approval=pr.approve(p,roles)
    with pytest.raises(ValueError,match="only OLS"): evaluate_bound(reg,pr,rr,p,path,estimator="Ridge")
    if method == 'median':
        with pytest.raises(ValueError, match='Unsupported MICE pipeline'): evaluate_bound(reg,pr,rr,p,path)
        return
    result=evaluate_bound(reg,pr,rr,p,path,m=3,sweeps=2)
    assert result['provenance']['configuration']['pipeline_approval_id']==approval.identity
    assert result['provenance']['configuration']['scaling']==([] if method is None else [[1,method]])
    assert result['coefficient_names']==['intercept','a','b','c']
    path.write_text(path.read_text()+'1,2,3,4\n')
    with pytest.raises(ValueError,match='Source content'): evaluate_bound(reg,pr,rr,p,path)

@pytest.mark.parametrize('method',['standard','minmax','median'])
def test_chain_scaling(method,tmp_path):
    from xtrust.science.mice_regression import evaluate_fold
    rng=np.random.default_rng(4); x=rng.normal(size=(60,3)); y=x.sum(axis=1)+rng.normal(size=60); x[::5,0]=np.nan
    args=(x.tolist(),y.tolist(),list(range(1,41)),list(range(41,61)))
    if method=='median':
        with pytest.raises(ValueError): evaluate_fold(*args,m=3,sweeps=2,scaling=[(0,method)])
        return
    a=evaluate_fold(*args,m=3,sweeps=2); b=evaluate_fold(*args,m=3,sweeps=2,scaling=[(0,method)])
    np.testing.assert_allclose(a['chain_predictions'],b['chain_predictions'],atol=1e-10)
    for c,d in zip(a['coefficients'],b['coefficients']):
        for k in c: np.testing.assert_allclose(c[k],d[k],atol=1e-10)
