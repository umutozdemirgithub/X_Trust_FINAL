"""Sequence-only catalog: deliberately separate from tabular estimators."""
from .model_catalog import numeric, choice
from .cnn_validation import evaluate_cnn


def sequence_specs(task):
    if task not in ('regression','classification'):
        return []
    fields=[numeric('length','Window length',8,2,256,True),numeric('horizon','Forecast horizon',1,1,256,True),numeric('window_stride','Window stride / Pencere adımı',1,1,256,True),numeric('embargo','Gap / Embargo (rows)',0,0,1000,True),numeric('layers','Convolution layers',1,1,6,True),numeric('epochs','Epochs',10,1,100,True),choice('optimizer','Optimizer','Adam',['Adam','AdamW','SGD','RMSprop'])]
    for i in range(1,7):
        fields.extend([numeric(f'filters_{i}',f'Layer {i} filters',16,1,128,True),numeric(f'kernel_{i}',f'Layer {i} kernel',3,1,64,True),numeric(f'padding_{i}',f'Layer {i} padding',0,0,32,True),numeric(f'stride_{i}',f'Layer {i} stride',1,1,8,True),numeric(f'dilation_{i}',f'Layer {i} dilation',1,1,8,True),choice(f'pool_{i}',f'Layer {i} pooling','none',['none','max','average']),numeric(f'pool_size_{i}',f'Layer {i} pool size',2,2,256,True),choice(f'activation_{i}',f'Layer {i} activation','relu',['relu','gelu','tanh','silu','leaky_relu']),numeric(f'dropout_{i}',f'Layer {i} dropout',0,0,.8),choice(f'bn_{i}',f'Layer {i} batch normalization','off',['off','on'])])
    return [dict(key='cnn',label='PyTorch CNN '+('Regressor' if task=='regression' else 'Classifier'),parameters=fields,validation='purged_chronological',input='ordered_sequence')]


def sequence_config(task, values):
    import math
    specs=sequence_specs(task)
    if not specs or not isinstance(values,dict): raise ValueError('Invalid sequence configuration')
    fields=specs[0]['parameters']; p={}
    if set(values)-{f['key'] for f in fields}: raise ValueError('Unknown CNN parameter')
    for f in fields:
        k=f['key']; v=values.get(k,f['default'])
        if f['kind']=='choice':
            if v not in f['choices']: raise ValueError('Invalid '+k)
        else:
            if type(v) not in (int,float) or not math.isfinite(v) or not f['minimum']<=v<=f['maximum']: raise ValueError('Invalid '+k)
            if f['kind']=='integer':
                if int(v)!=v: raise ValueError('Integer required: '+k)
                v=int(v)
        p[k]=v
    layers=[dict(filters=p[f'filters_{i}'],kernel_size=p[f'kernel_{i}'],padding=p[f'padding_{i}'],stride=p[f'stride_{i}'],dilation=p[f'dilation_{i}'],pool=p[f'pool_{i}'],pool_size=p[f'pool_size_{i}'],activation=p[f'activation_{i}'],dropout=p[f'dropout_{i}'],batch_norm=p[f'bn_{i}']=='on') for i in range(1,p['layers']+1)]
    return dict(length=p['length'],horizon=p['horizon'],window_stride=p['window_stride'],embargo=p['embargo'],params=dict(conv_layers=layers,epochs=p['epochs'],optimizer=p['optimizer'],kernel_size=1))


def run_sequence(x,y,*,task,values,boundaries,segments=None,seed=42):
    config=sequence_config(task,values)
    folds=evaluate_cnn(x,y,task=task,boundaries=boundaries,segments=segments,seed=seed,**config)
    return dict(manifest=dict(model='cnn',task=task,seed=seed,device='cpu',validation='purged_chronological',boundaries=[list(b) for b in boundaries],**config),folds=folds)
