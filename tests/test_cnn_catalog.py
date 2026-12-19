import numpy as np
import pytest
from xtrust.science.cnn_catalog import sequence_specs, sequence_config, run_sequence
from xtrust.science.model_catalog import models

def test_separate_catalog():
    assert sequence_specs('regression')[0]['key']=='cnn'
    assert not any(m['key']=='cnn' for m in models('regression'))
    assert sequence_config('classification',{'layers':2,'filters_2':7})['params']['conv_layers'][1]['filters']==7
    with pytest.raises(ValueError): sequence_config('regression',{'layers':7})
    with pytest.raises(ValueError): sequence_config('regression',{'unknown':1})

def test_service():
    pytest.importorskip('torch')
    x=np.arange(240,dtype=float).reshape(120,2)
    r=run_sequence(x,np.sin(x[:,0]),task='regression',values={'epochs':1},boundaries=[(30,60,90)])
    assert r['manifest']['length']==8 and r['manifest']['device']=='cpu'
    assert len(r['folds'][0]['predictions'])==22
