"""Application boundary for explicit multi-target experiments on numeric records."""
import numpy as np
from xtrust.science.multioutput_training import fit_fold


def run_multioutput(records, features, targets, folds, task, seed=42, name=None, params=None):
    features, targets = list(features), list(targets)
    if not features or len(set(features)) != len(features) or set(features) & set(targets):
        raise ValueError('Predictors must be unique and disjoint from targets')
    if not 2 <= len(targets) <= 20 or len(set(targets)) != len(targets):
        raise ValueError('Select 2–20 unique targets')
    def number(value):
        return np.nan if value is None or value == '' else float(value)
    x = [[number(row[f]) for f in features] for row in records]
    y = [[number(row[t]) for t in targets] for row in records]
    results = [fit_fold(x, y, fold['train_indices'], fold['evaluation_indices'], targets, task, seed, name, params) for fold in folds]
    if not results:
        raise ValueError('At least one fold required')
    return {'task': task, 'features': features, 'targets': targets, 'folds': results, 'seed': seed}


def run_numeric_holdout(records, features, targets, task, seed=42, name=None, protected_columns=()):
    """Separate exploratory validation; explicit predictors and deterministic split."""
    from sklearn.model_selection import train_test_split
    if set(protected_columns) & (set(features) | set(targets)):
        raise ValueError("Identifier, group and timestamp columns cannot be predictors or targets")
    if len(records) < 10:
        raise ValueError('At least 10 rows required')
    tr, va = train_test_split(list(range(len(records))), test_size=0.25, random_state=seed)
    result = run_multioutput(records, features, targets, [{'train_indices': tr, 'evaluation_indices': va}], task, seed, name)
    fold = result['folds'][0]
    return {'task': task, 'targets': result['targets'], 'features': result['features'], 'seed': seed, 'validation_rows': len(va), 'metrics': fold.get('metrics', {}), 'per_target': fold.get('per_target', []), 'per_label': fold.get('per_label', []), 'model': name or ('logistic' if task == 'multilabel' else 'ridge'), 'fit_scope': 'fold_train_only', 'validation_mode': 'random_holdout_75_25', 'training_rows': len(tr)}


def export_holdout_report(result, path):
    """Export evaluation metadata and aggregate metrics, never raw records."""
    import json
    from pathlib import Path
    if result.get('validation_mode') != 'random_holdout_75_25' or result.get('task') not in ('multilabel', 'multioutput_regression'):
        raise ValueError('No multi-target validation report available')
    keys = ('task','targets','features','seed','validation_rows','training_rows','metrics','per_target','per_label','model','fit_scope','validation_mode')
    payload = {'schema':'xtrust-multitarget-report-v1', **{k:result[k] for k in keys}}
    if result.get("audit"):
        payload["audit"] = result["audit"]
    if result.get("provenance"):
        payload["provenance"] = result["provenance"]
    text = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2)+'\n'
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(text)


def run_csv_multi_holdout(records, columns, features, targets, task, seed=42, name=None, protected_columns=()):
    """Translate the Data Hub's positional CSV row contract to named predictors.

    Preserve the exact selected role order; never silently include protected
    columns as features. The existing holdout engine remains authoritative.
    """
    columns=list(columns)
    if len(columns)!=len(set(columns)):
        raise ValueError("Ambiguous CSV schema")
    selected=list(features)+list(targets)
    if len(selected)!=len(set(selected)) or not set(selected)<=set(columns):
        raise ValueError("Invalid multi-target CSV roles")
    if set(selected)&set(protected_columns):
        raise ValueError("Identifier, group and timestamp columns cannot be predictors or targets")
    indices=[columns.index(n) for n in selected]
    rows=[]
    for row in records:
        if len(row)!=len(columns):
            raise ValueError("CSV row/schema mismatch")
        rows.append({n:row[i] for n,i in zip(selected,indices)})
    return run_numeric_holdout(rows,features,targets,task,seed,name,protected_columns)
