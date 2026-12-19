import numpy as np
import pytest
pytest.importorskip('torch')
from xtrust.science.cnn_arena import evaluate_arena

@pytest.mark.parametrize('task',['regression','classification'])
def test_matched_arena(task):
    x=np.arange(240,dtype=float).reshape(120,2)/240
    y=np.sin(x[:,0]) if task=='regression' else np.arange(120)%3
    kw=dict(task=task,length=5,boundaries=[(40,80,120)],params={'epochs':2})
    a=evaluate_arena(x,y,**kw)['folds'][0]
    changed=y.copy(); changed[80:]=changed[80:]+100 if task=='regression' else (changed[80:]+1)%3
    b=evaluate_arena(x,changed,**kw)['folds'][0]
    np.testing.assert_array_equal(a['truth'],y[a['target_indices']])
    assert len(a['predictions'])==4
    for name,p in a['predictions'].items():
        assert p.shape==a['truth'].shape
        np.testing.assert_allclose(p,b['predictions'][name])
