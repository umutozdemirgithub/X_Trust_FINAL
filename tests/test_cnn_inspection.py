import pytest
pytest.importorskip('torch')
from xtrust.science.torch_cnn import build_network
from xtrust.science.cnn_inspection import inspect_network

def test_actual_shapes_and_state():
    net,_=build_network(2,12,3,{'conv_layers':[{'filters':8,'kernel_size':3,'pool':'max','pool_size':2,'batch_norm':True}]})
    net.train()
    rows=inspect_network(net,2,12)
    assert rows[0]['shape']==[2,12]
    assert next(r for r in rows if r['layer']=='Conv1d')['shape']==[8,10]
    assert next(r for r in rows if r['layer']=='MaxPool1d')['shape']==[8,5]
    assert rows[-1]['shape']==[3]
    assert all(m.training for m in net.modules())
