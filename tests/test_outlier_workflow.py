import csv
from types import SimpleNamespace
import numpy as np
import pytest
from xtrust.application.data_hub import profile_file
from xtrust.application.data_roles import DataRoles, DataRoleRegistry
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.outlier_workflow import evaluate_bound
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.science.preprocessing import prepare

@pytest.mark.parametrize('method',['isolation_forest','lof','mahalanobis','mcd','elliptic_envelope','pca'])
def test_bound(tmp_path,method):
    path=tmp_path/'data.csv'
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['a','b','y']);w.writerows(np.random.default_rng(42).normal(size=(80,3)))
    s=profile_file(str(path),retain_records=True)
    roles=DataRoles(s['sha256'],tuple(s['columns']),2,(0,1))
    rr=DataRoleRegistry(None);rr.current=roles
    p=prepare(s['records'],s['columns'],s['sha256'],2,-1,'ordered',75,12,42,False,[])
    p.manifest['role_identity']=roles.identity
    lock=LockedProtocol.from_prepared(p);ids=[i for i,_ in p.partitions['train']]
    lock=lock.with_validation(dict(source_sha256=s['sha256'],split_id=lock.split_id,outer_holdout_used=False,folds=[dict(train_ids=ids[:40],validation_ids=ids[40:])]))
    reg=SimpleNamespace(require=lambda *a:lock);pr=PipelineRegistry();pr.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest['pipeline_spec'])
    args=(reg,pr,rr,p,path,method)
    with pytest.raises(ValueError):evaluate_bound(*args,[0,1])
    approval=pr.approve(p,roles)
    with pytest.raises(ValueError):evaluate_bound(*args,[0,2])
    a=evaluate_bound(*args,[0,1]);b=evaluate_bound(*args,[0,1])
    assert a['result_sha256']==b['result_sha256']
    assert a['folds'][0]['n_fit']==40
    assert a['folds'][0]['validation_ids']==ids[40:]
    assert a['provenance']['configuration']['pipeline_approval_id']==approval.identity
    path.write_text(path.read_text()+'1,2,3\n')
    with pytest.raises(ValueError,match='Source content'):evaluate_bound(*args,[0,1])
