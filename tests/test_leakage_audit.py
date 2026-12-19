import copy
import pytest
from test_locked_training import setup
from xtrust.science.leakage_audit import audit_leakage
from xtrust.science.model_training import run_experiment


def test_clean_locked():
    rows,p,_,lock=setup()
    assert not audit_leakage(rows,p,lock)['blocked']


def test_overlap_blocks_training():
    rows,p,_,lock=setup()
    p.partitions['test'].append(p.partitions['train'][0])
    assert audit_leakage(rows,p,lock)['blocked']
    with pytest.raises(ValueError,match='Leakage audit'):
        run_experiment(rows,p,'regression','linear','kfold',3,42,0,1,lock)


def test_proxy_is_warning_and_holdout_target_not_used():
    rows,p,_,lock=setup(); rows=copy.deepcopy(rows)
    for i in range(len(rows)):
        rows[i][0]=str(float(rows[i][3])*2+1)
    a=audit_leakage(rows,p,lock)
    assert any(i['kind']=='high_target_correlation' for i in a['issues'])
    for i,_ in p.partitions['test']: rows[i-1][3]='999999'
    assert audit_leakage(rows,p,lock)==a


def test_duplicate_and_scope():
    rows,p,_,lock=setup(); rows=copy.deepcopy(rows)
    rows[p.partitions['test'][0][0]-1]=rows[p.partitions['train'][0][0]-1].copy()
    p.manifest['fit_scope']='all_data'
    kinds={i['kind'] for i in audit_leakage(rows,p,lock)['issues']}
    assert {'duplicate_partition_overlap','unsafe_preprocessing_scope'} <= kinds
