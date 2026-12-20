"""Revalidate explicit sequence approval before invoking the training engine."""
from datetime import datetime, timezone
from xtrust.application.sequence_audit import assess, require
from xtrust.application.sequence_training import run_csv_sequence


def run_approved_sequence(records, columns, task, target, features, time, group,
                          values, seed=42, arena=False, train_pct=60, val_pct=20,
                          *, assessment_id, reason=''):
    # Snapshot once: audit and training must consume identical data/configuration.
    args = (tuple(tuple(r) for r in records), tuple(columns), task, target,
            tuple(features), time, group, dict(values), seed, arena, train_pct, val_pct)
    receipt = require(*args, assessment_id=assessment_id, reason=reason)
    receipt['approved_utc'] = datetime.now(timezone.utc).isoformat()
    result = run_csv_sequence(*args)
    result['manifest']['scientific_audit'] = receipt
    return result
