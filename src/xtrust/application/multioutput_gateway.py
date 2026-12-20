"""Explicit audit boundary for exploratory multi-target holdout execution."""
from sklearn.model_selection import train_test_split
from xtrust.application.multioutput_audit import assess, require
from xtrust.application.multioutput import run_numeric_holdout


def _context(records, features, targets, seed, protected_columns):
    if protected_columns:
        raise ValueError('Protected group/time/identifier roles require a separate isolation protocol')
    if len(records) < 10:
        raise ValueError('At least 10 rows required')
    tr, va = train_test_split(list(range(len(records))), test_size=0.25, random_state=seed)
    return [{'train_indices': tr, 'evaluation_indices': va}]


def assess_holdout(records, features, targets, seed=42, protected_columns=()):
    return assess(records, features, targets, _context(records, features, targets, seed, protected_columns))


def run_approved_holdout(records, features, targets, task, *, assessment_id, reason='', seed=42, name=None, protected_columns=()):
    folds = _context(records, features, targets, seed, protected_columns)
    receipt = require(records, features, targets, folds, assessment_id, reason)
    result = run_numeric_holdout(records, features, targets, task, seed, name, protected_columns)
    result['audit'] = receipt
    return result


def csv_records(records, columns, features, targets):
    columns, selected = list(columns), list(features)+list(targets)
    if len(set(columns)) != len(columns) or len(set(selected)) != len(selected) or not set(selected) <= set(columns):
        raise ValueError('Invalid CSV roles')
    indices = [columns.index(n) for n in selected]
    result = []
    for row in records:
        if len(row) != len(columns):
            raise ValueError('CSV row/schema mismatch')
        result.append(dict(zip(selected, (row[i] for i in indices))))
    return result


def run_approved_csv(records, columns, features, targets, task, name, protected, assessment_id, reason):
    return run_approved_holdout(csv_records(records, columns, features, targets), features, targets, task,
                                name=name, protected_columns=protected, assessment_id=assessment_id, reason=reason)
