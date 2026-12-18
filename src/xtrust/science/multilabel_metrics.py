"""Evaluation for explicitly ordered, independent binary label columns."""
import numpy as np
from sklearn import metrics as m


def evaluate(y, predicted, labels, probabilities=None):
    labels=list(labels)
    y=np.asarray(y); p=np.asarray(predicted)
    if len(labels)<2 or len(set(labels))!=len(labels) or y.ndim!=2 or y.shape!=p.shape or y.shape[1]!=len(labels) or not len(y):
        raise ValueError('Invalid multilabel dimensions or labels')
    if not np.isin(y,[0,1]).all() or not np.isin(p,[0,1]).all():
        raise ValueError('Targets and predictions must be binary indicators')
    scores=None if probabilities is None else np.asarray(probabilities,dtype=float)
    if scores is not None and (scores.shape!=y.shape or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any()):
        raise ValueError('Invalid independent label probabilities')
    result={'Subset Accuracy':float(m.accuracy_score(y,p)), 'Hamming Loss':float(m.hamming_loss(y,p))}
    for avg in ('micro','macro','weighted','samples'):
        for title,fn in [('Precision',m.precision_score),('Recall',m.recall_score),('F1',m.f1_score)]:
            result[f'{title} ({avg})']=float(fn(y,p,average=avg,zero_division=0))
    matrices=m.multilabel_confusion_matrix(y,p); rows=[]
    for i,label in enumerate(labels):
        t=y[:,i]; row={'label':label,'support':int(t.sum()),'confusion':matrices[i].tolist(),'roc_auc':None,'average_precision':None,'roc':[],'pr':[]}
        if scores is not None and t.any() and not t.all():
            s=scores[:,i]; fpr,tpr,_=m.roc_curve(t,s); precision,recall,_=m.precision_recall_curve(t,s)
            row.update(roc_auc=float(m.roc_auc_score(t,s)),average_precision=float(m.average_precision_score(t,s)),roc=np.column_stack([fpr,tpr]).tolist(),pr=np.column_stack([recall,precision]).tolist())
        rows.append(row)
    return {'metrics':result,'per_label':rows}
