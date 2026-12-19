"""Report matched outer-fold predictions without refitting or pooling folds."""
import csv
import io
import math


def arena_summary(report):
    task = report.get('manifest', {}).get('task')
    metric = 'accuracy' if task == 'classification' else 'rmse'
    folds = report.get('folds', [])
    if not folds or not all(isinstance(f.get('predictions'), dict) and isinstance(f.get('metrics'), dict) for f in folds):
        return []
    names = set(folds[0]['metrics'])
    if any(set(f['metrics']) != names for f in folds):
        raise ValueError('Inconsistent Arena models')
    rows = []
    for name in sorted(names):
        scores = [float(f['metrics'][name][metric]) for f in folds]
        if not all(math.isfinite(v) for v in scores):
            raise ValueError('Nonfinite metric')
        rows.append(dict(model=name, metric=metric, score=sum(scores)/len(scores), folds=len(scores)))
    return sorted(rows, key=lambda r: (-r['score'] if metric=='accuracy' else r['score'], r['model']))


def arena_csv(report):
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    provenance = report.get("provenance")
    fields = ["run_id","source_sha256","configuration_sha256"] if provenance else []
    values = [provenance[k] for k in fields]
    writer.writerow(['fold','target_index','model','truth','prediction'] + fields)
    for i, f in enumerate(report.get('folds', []), 1):
        if not isinstance(f.get('predictions'), dict) or 'metrics' not in f:
            raise ValueError('Arena report required')
        for name, pred in sorted(f['predictions'].items()):
            if not len(pred)==len(f['truth'])==len(f['target_indices']):
                raise ValueError('Unmatched prediction lengths')
            for idx, truth, value in zip(f['target_indices'],f['truth'],pred):
                writer.writerow([i,idx,name,truth,value] + values)
    return out.getvalue()


def prediction_series(report):
    """Keep fold boundaries and raw target indices; never interpolate classes."""
    result = []
    for i, fold in enumerate(report.get('folds', []), 1):
        predictions = fold['predictions']
        if not isinstance(predictions, dict):
            predictions = {'cnn': predictions}
        truth = list(fold['truth']); indices = list(fold['target_indices'])
        for name, values in sorted(predictions.items()):
            if not len(values) == len(truth) == len(indices):
                raise ValueError('Unmatched prediction lengths')
            classification = report['manifest']['task'] == 'classification'
            result.append(dict(fold=i, model=name, indices=indices, truth=truth, prediction=list(values), classification=classification))
    return result
