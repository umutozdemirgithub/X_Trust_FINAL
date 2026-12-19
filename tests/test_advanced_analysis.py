import copy
import pytest
from test_locked_training import setup
from xtrust.application.advanced_analysis import advanced_json

def test_training_only():
    rows,p,_,lock=setup()
    before=advanced_json(rows,p,lock,'target_regression',0,1)
    rows=copy.deepcopy(rows)
    for i,_ in p.partitions['test']: rows[i-1][3]='999999'
    assert advanced_json(rows,p,lock,'target_regression',0,1)==before

def test_guard():
    rows,p,_,lock=setup()
    with pytest.raises(ValueError): advanced_json(rows,p,None,'quality',0,1)
    p.partitions['test'].append(p.partitions['train'][0])
    with pytest.raises(ValueError): advanced_json(rows,p,lock,'quality',0,1)

def test_dispatch():
    rows,p,_,lock=setup()
    for method in ('quality','normality','numeric','vif','pca','leakage'):
        assert 'train_only' in advanced_json(rows,p,lock,method,0,1)
