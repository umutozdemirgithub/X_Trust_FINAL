"""Strict multiclass evaluation primitives; scores are aligned to explicit labels."""
import numpy as np
from sklearn import metrics as m


def evaluate(y, predicted, labels, probabilities):
    labels=list(labels)
    y=np.asarray(y); predicted=np.asarray(predicted); p=np.asarray(probabilities,dtype=float)
    if len(labels)<3 or len(set(labels))!=len(labels) or y.ndim!=1 or predicted.shape!=y.shape or not len(y):
        raise ValueError('Invalid multiclass labels or targets')
    if not set(y)<=set(labels) or not set(predicted)<=set(labels):
        raise ValueError('Unknown class')
    if p.shape!=(len(y),len(labels)) or not np.isfinite(p).all() or (p<0).any() or (p>1).any() or not np.allclose(p.sum(axis=1),1,atol=1e-6):
        raise ValueError('Invalid aligned probabilities')
    cm=m.confusion_matrix(y,predicted,labels=labels)
    metrics={'Accuracy':float(m.accuracy_score(y,predicted))}
    for average in ('macro','micro','weighted'):
        for title,fn in [('Precision',m.precision_score),('Recall',m.recall_score),('F1',m.f1_score)]:
            metrics[f'{title} ({average})']=float(fn(y,predicted,labels=labels,average=average,zero_division=0))
    truth=np.column_stack([y==label for label in labels]); per_class=[]
    for i,label in enumerate(labels):
        t=truth[:,i]; s=p[:,i]; row={'label':label,'support':int(t.sum()),'roc_auc':None,'average_precision':None,'roc':[],'pr':[]}
        if t.any() and not t.all():
            fpr,tpr,_=m.roc_curve(t,s); precision,recall,_=m.precision_recall_curve(t,s)
            row.update(roc_auc=float(m.roc_auc_score(t,s)),average_precision=float(m.average_precision_score(t,s)),roc=np.column_stack([fpr,tpr]).tolist(),pr=np.column_stack([recall,precision]).tolist())
        per_class.append(row)
    metrics['ROC-AUC (macro OvR)']=float(np.mean([r['roc_auc'] for r in per_class])) if all(r['roc_auc'] is not None for r in per_class) else None
    metrics['Log Loss']=float(-np.log(np.clip(p[truth],np.finfo(float).eps,1)).mean())
    metrics['Brier Score (multiclass)']=float(np.mean(np.sum((p-truth)**2,axis=1)))
    return {'metrics':metrics,'confusion':cm.tolist(),'per_class':per_class}
