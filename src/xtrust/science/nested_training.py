"""Bounded nested grid evaluation; independent outer holdout is never read."""
from xtrust.domain.locked_protocol import training_plan
from xtrust.science.model_training import refit_fold, _matrix
from xtrust.science.model_catalog import configuration, build


def run_nested(records, prepared, task, name, candidates, protocol, k, seed):
    import numpy as np
    from threadpoolctl import threadpool_limits
    if (task, name) not in {('regression', 'ridge'), ('classification', 'logistic')}:
        raise ValueError('Nested engine currently supports Ridge and Logistic Regression')
    if not 2 <= len(candidates) <= 16 or any(not isinstance(c, dict) for c in candidates):
        raise ValueError('Provide 2–16 explicit parameter maps')
    configs = [configuration(task, name, c) for c in candidates]
    if len({tuple(sorted(c.items())) for c in configs}) != len(configs):
        raise ValueError('Duplicate candidate configurations')
    plan = training_plan(protocol, prepared, 'nested', k, seed, 0)
    m = prepared.manifest
    if len(records) > 30000 or len(records)*len(m['source_columns']) > 500000:
        raise ValueError('Nested data budget exceeded')
    if sum(len(f.get('inner_folds', [])) for f in plan['folds'])*len(configs)>500:
        raise ValueError('Nested fit budget exceeded')
    def evaluate(fold, config):
        fit = refit_fold(records, m, fold)
        if any(s['kind']=='exact_target_copy' for s in fit.manifest['leakage_flags']):
            raise ValueError('Target copy detected')
        ti,x,y,features = _matrix(fit,'train',task)
        vi,z,a,_ = _matrix(fit,'validation',task)
        if set(ti)!=set(fold['train_ids']) or set(vi)!=set(fold['validation_ids']):
            raise ValueError('Fold membership changed')
        if task=='classification' and (len(set(y))<2 or not set(a)<=set(y)):
            raise ValueError('Invalid class coverage')
        model=build(task,name,config,seed,len(x),len(features),len(set(y)) if task=='classification' else 2)
        model.fit(x,y)
        pred=model.predict(z)
        loss=float(np.mean((pred-a)**2)) if task=='regression' else float(np.mean(pred!=a))
        if not np.isfinite(loss): raise ValueError('Nonfinite loss')
        return loss
    results=[]
    with threadpool_limits(limits=1):
        for fold in plan['folds']:
            inner=fold.get('inner_folds',[])
            if len(inner)<2: raise ValueError('Missing inner folds')
            scores=[float(np.mean([evaluate(f,c) for f in inner])) for c in configs]
            best=min(range(len(scores)),key=scores.__getitem__)
            results.append(dict(train_ids=fold['train_ids'],evaluation_ids=fold['validation_ids'],inner_folds=inner,inner_scores=scores,selected=configs[best],outer_loss=evaluate(fold,configs[best])))
    return dict(schema='xtrust-nested-v1',split_id=protocol.split_id,validation_id=protocol.validation_id,task=task,model=name,candidates=configs,metric='MSE' if task=='regression' else 'error_rate',folds=results,outer_mean=float(np.mean([f['outer_loss'] for f in results])),outer_test_used=False)
