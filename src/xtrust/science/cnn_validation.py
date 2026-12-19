"""Nested chronological evaluation for explicit CNN windows."""
import numpy as np
from .cnn_inspection import inspect_network
from .torch_cnn import TorchCNN, ordered_windows, purged_split


def evaluate_cnn(x, y, *, task, length, horizon=1, boundaries, segments=None, seed=42, params=None, window_stride=1, embargo=0):
    """Each (inner, outer, end) triple defines disjoint raw-row partitions.

    Outer test labels are never passed to fit. Returns predictions and raw target
    indices for comparison with other models on exactly the same samples.
    """
    w,t,m=ordered_windows(x,y,length=length,horizon=horizon,segments=segments,window_stride=window_stride)
    results=[]; previous_end=0
    for inner,outer,end in boundaries:
        if not (0<inner<outer<end<=len(x)) or outer<previous_end:
            raise ValueError('Invalid or overlapping outer test boundaries')
        fit=np.flatnonzero(m.max(axis=1)<outer)
        test=np.flatnonzero((m.min(axis=1)>=outer+embargo)&(m.max(axis=1)<end))
        if not len(test): raise ValueError('No outer test windows')
        a,b=purged_split(m[fit],inner,embargo)
        model=TorchCNN(task,seed,**(params or {})).fit(w[fit],t[fit],memberships=m[fit],boundary=inner,embargo=embargo)
        pred=model.predict(w[test]); truth=t[test]
        if task=='classification':
            if not np.isin(truth,model.classes_).all(): raise ValueError('Unseen outer test class')
            metrics={'accuracy':float(np.mean(pred==truth))}
        else:
            metrics={'mae':float(np.mean(np.abs(pred-truth))), 'rmse':float(np.sqrt(np.mean((pred-truth)**2)))}
        results.append(dict(train_rows=m[fit[a]],validation_rows=m[fit[b]],test_rows=m[test],target_indices=m[test,-1],predictions=pred,truth=truth,metrics=metrics,loss=model.loss_curve_,validation_loss=model.validation_loss_curve_,learning_rate=model.learning_rate_curve_,best_epoch=model.best_epoch_,tensor_shapes=inspect_network(model.network_,w.shape[2],w.shape[1])))
        previous_end=end
    if not results: raise ValueError('No evaluation folds')
    return results
