import numpy as np
import pytest
pytest.importorskip('torch')
from xtrust.science.cnn_validation import evaluate_cnn

@pytest.mark.parametrize('task',['regression','classification'])
def test_nested(task):
    x=np.arange(240,dtype=float).reshape(120,2)
    y=np.sin(x[:,0]) if task=='regression' else np.arange(120)%3
    kw=dict(task=task,length=5,boundaries=[(30,60,90),(60,90,120)],params={'epochs':2})
    a=evaluate_cnn(x,y,**kw)
    for f in a:
        sets=[set(f[k].ravel()) for k in ('train_rows','validation_rows','test_rows')]
        assert not sets[0]&sets[1] and not sets[0]&sets[2] and not sets[1]&sets[2]
        np.testing.assert_array_equal(f['truth'],y[f['target_indices']])
    changed=y.copy(); changed[60:]=changed[60:]+100 if task=='regression' else (changed[60:]+1)%3
    b=evaluate_cnn(x,changed,**kw)
    np.testing.assert_allclose(a[0]['predictions'],b[0]['predictions'])

def test_invalid():
    x=np.ones((100,2)); y=np.arange(100)
    with pytest.raises(ValueError): evaluate_cnn(x,y,task='regression',length=5,boundaries=[(20,40,70),(30,60,90)],params={'epochs':1})
