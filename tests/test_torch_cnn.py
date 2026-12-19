import numpy as np
import pytest
pytest.importorskip('torch')
from xtrust.science.torch_cnn import ordered_windows,purged_split,TorchCNN

def test_windows():
    x=np.arange(40).reshape(20,2); y=np.arange(20)
    w,t,m=ordered_windows(x,y,length=4,horizon=2,segments=np.repeat([0,1],10))
    assert t[0]==5 and len(w)==10
    a,b=purged_split(m,10)
    assert not set(m[a].ravel()) & set(m[b].ravel())

@pytest.mark.parametrize('task',['regression','classification'])
def test_cnn(task):
    x=np.arange(120,dtype=float).reshape(60,2); y=np.arange(60)%3 if task=='classification' else np.sin(x[:,0])
    w,t,m=ordered_windows(x,y,length=5)
    a=TorchCNN(task,42,epochs=2).fit(w,t,memberships=m,boundary=40)
    b=TorchCNN(task,42,epochs=2).fit(w,t,memberships=m,boundary=40)
    np.testing.assert_allclose(a.predict(w),b.predict(w))
    np.testing.assert_allclose(a.mean_,w[a.internal_train_indices_].mean(axis=(0,1)))
    assert len(a.validation_loss_curve_)==2
    if task=='classification': np.testing.assert_allclose(a.predict_proba(w).sum(axis=1),1,atol=1e-6)
    with pytest.raises(ValueError): a.predict(x)

def test_network_designer():
    from xtrust.science.torch_cnn import build_network
    import torch
    layers=[dict(filters=8,kernel_size=3,padding=1,pool='max',batch_norm=True),dict(filters=4,kernel_size=2,activation='gelu',dropout=.1)]
    net,work=build_network(2,8,3,dict(conv_layers=layers))
    assert net(torch.zeros(4,2,8)).shape==(4,3) and work>0
    with pytest.raises(ValueError): build_network(2,2,3,dict(conv_layers=layers))
    x=np.arange(240,dtype=float).reshape(120,2); y=np.sin(x[:,0]); w,t,m=ordered_windows(x,y,length=8)
    model=TorchCNN('regression',42,epochs=3,conv_layers=layers,optimizer='AdamW',scheduler='plateau',patience=2).fit(w,t,memberships=m,boundary=80)
    assert model.predict(w).shape==(len(w),) and 1<=model.best_epoch_<=3
