"""Validation-only comparison using the existing scientific engine."""
from xtrust.science.model_training import run_experiment
from xtrust.application.comparison_statistics import describe, radar_scores

METRICS = {
    'regression': ('MAE','MSE','RMSE','R²','MAPE (%)','SMAPE (%)','MedAE','Pearson','Spearman','fit_ms','predict_ms'),
    'classification': ('Accuracy','Balanced Accuracy','Precision (macro)','Recall (macro)','F1 (macro)','F1 (micro)','F1 (weighted)','ROC-AUC','Average Precision','MCC','G-Mean','Log Loss','fit_ms','predict_ms'),
}

def compare(records, prepared, task, models, metrics, mode, k, seed, gap, progress=None, cancelled=None, protocol=None, *, feature_context=None):
    if task not in METRICS or not metrics or len(set(metrics)) != len(metrics) or not set(metrics)<=set(METRICS[task]):
        raise ValueError('Select unique supported metrics')
    if mode == 'test':
        raise ValueError('Independent test is locked during comparison')
    if not models or len(models)>32 or len({m['name'] for m in models})!=len(models):
        raise ValueError('Select 1–32 unique models')
    results=[]; reference=None
    for index, model in enumerate(models):
        if cancelled and cancelled(): raise ValueError("Comparison cancelled; no partial ranking published")
        if progress: progress(index, len(models), model["name"])
        if feature_context is None:
            r=run_experiment(records,prepared,task,model['name'],mode,k,seed,gap,model.get('params',{}), protocol=protocol)
        else:
            from xtrust.application.model_training import run_selected_experiment
            roles, registry, draft, approval = feature_context
            if draft is None or approval is None:
                raise ValueError('Feature comparison requires approved draft')
            r=run_selected_experiment(records,prepared,roles,registry,protocol,task,model['name'],mode,k,seed,gap,model.get('params',{}),draft,approval)
        membership=[(f['train_ids'],f['evaluation_ids']) for f in r['folds']]
        if reference is None: reference=membership
        elif membership!=reference: raise ValueError('Comparison fold mismatch')
        results.append(r)
        if cancelled and cancelled(): raise ValueError("Comparison cancelled; no partial ranking published")
    if progress: progress(len(models), len(models), "")
    result = {'kind':'comparison','task':task,'mode':mode,'metrics':list(metrics),'seed':seed,'experiments':results,
            'rows':[{'model':r['model_label'],'values':{m:r[m] if m in ('fit_ms','predict_ms') else r['metrics'].get(m) for m in metrics},'fold_mean':{m:r['fold_mean'].get(m) for m in metrics},'fold_sd':{m:r['fold_sd'].get(m) for m in metrics}} for r in results]}

    # Timing aggregates are totals, but fold summaries must be per-fold.
    import statistics
    for row, experiment in zip(result['rows'], results):
        for metric in ('fit_ms', 'predict_ms'):
            if metric in metrics:
                values = [f[metric] for f in experiment['folds']]
                row['fold_mean'][metric] = statistics.mean(values)
                row['fold_sd'][metric] = statistics.stdev(values) if len(values) > 1 else None
    if protocol is not None:
        result.update(split_id=protocol.split_id, validation_id=protocol.validation_id)
    result['statistics'] = describe(result, LOWER)
    result['radar'] = radar_scores(result, LOWER)
    return result

# Error and latency metrics minimize; remaining supported scores maximize.
LOWER = frozenset(('MAE','MSE','RMSE','MAPE (%)','SMAPE (%)','MedAE','Log Loss','fit_ms','predict_ms'))

def leaderboard(result, metric):
    import math
    if metric not in result['metrics']:
        raise ValueError('Metric not selected')
    def key(row):
        v=row['values'].get(metric)
        if v is None or not math.isfinite(v): return (1,0)
        return (0,v if metric in LOWER else -v)
    return sorted(result['rows'],key=key)
