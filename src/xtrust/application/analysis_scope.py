"""Validated training-only raw snapshot for scientific analysis."""
import json
import math
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.application.explorer import Explorer


def training_snapshot(records, prepared, protocol):
    if not isinstance(protocol, LockedProtocol) or not protocol.validation_json:
        raise ValueError('Approved protocol required')
    if LockedProtocol.from_prepared(prepared).with_validation(json.loads(protocol.validation_json)['plan']) != protocol:
        raise ValueError('Protocol mismatch')
    explorer, profile = split_training_snapshot(records, prepared)
    return explorer, {**profile, 'scope':'train_only', 'validation_id':protocol.validation_id}


def split_training_snapshot(records, prepared):
    """Descriptive training partition, before validation protocol approval.

    Validate outer membership, but do not claim CV approval. Only training raw
    rows are indexed or iterated; validation and test values are not accessed.
    """
    split = LockedProtocol.from_prepared(prepared)
    m = prepared.manifest
    if len(records) != m['source_rows']:
        raise ValueError('Source size mismatch')
    rows = tuple(tuple(records[i-1]) for i,_ in sorted(prepared.partitions['train']))
    return _snapshot(rows, m['source_columns'], m['source_sha256'],
                     scope='train_only_preview', split_id=split.split_id, validation_id=None)


def exploratory_snapshot(records, columns, dataset_id, *, holdout_reserved=False):
    """Full raw dataset exploration: never a confirmatory score or model input.

    A reserved holdout forbids full-data exploration. Callers must enforce this
    at the import boundary, before previews or aggregates are exposed.
    """
    if holdout_reserved is not False:
        raise ValueError('Reserved holdout cannot be explored')
    return _snapshot(tuple(tuple(r) for r in records), columns, dataset_id,
                     scope='exploratory_full_data', split_id=None, validation_id=None)


def _snapshot(rows, cols, source, *, scope, split_id, validation_id):
    if not rows or not cols or any(len(r)!=len(cols) for r in rows):
        raise ValueError('Invalid analysis row width or empty snapshot')
    missing, nonfinite, types = [], [], []
    for values in zip(*rows):
        present = [v for v in values if v.strip()]
        missing.append(len(rows)-len(present))
        bad = 0
        numeric = True
        for v in present:
            try: bad += int(not math.isfinite(float(v)))
            except ValueError: numeric = False
        nonfinite.append(bad)
        types.append('numeric' if present and numeric else 'text' if present else 'empty')
    explorer = Explorer(list(rows), types)
    return explorer, dict(columns=cols, types=types, missing=missing, nonfinite=nonfinite,
                          duplicates=len(rows)-len(explorer.counts), sha256=source,
                          scope=scope, split_id=split_id, validation_id=validation_id)
