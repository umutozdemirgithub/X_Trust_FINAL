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
    m = prepared.manifest
    cols = m['source_columns']
    if len(records) != m['source_rows']:
        raise ValueError('Source size mismatch')
    rows = [tuple(records[i-1]) for i,_ in sorted(prepared.partitions['train'])]
    if any(len(r)!=len(cols) for r in rows):
        raise ValueError('Invalid training row width')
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
    explorer = Explorer(rows, types)
    return explorer, dict(columns=cols, types=types, missing=missing, nonfinite=nonfinite,
                          duplicates=len(rows)-len(explorer.counts), sha256=m['source_sha256'],
                          scope='train_only', split_id=protocol.split_id, validation_id=protocol.validation_id)
