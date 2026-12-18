"""Bounded, read-only CSV inspection; full-data exploratory profile."""
import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Callable
from time import monotonic


def inspect_csv(path: Path, limit: int = 16 * 1024 * 1024, *, cancelled: Callable[[], bool] = lambda: False, progress: Callable[[int], None] = lambda n: None, timeout: float = 30.0, retain_records: bool = False) -> dict[str, Any]:
    deadline = monotonic() + timeout
    def check() -> None:
        if cancelled():
            raise InterruptedError("Cancelled")
        if monotonic() >= deadline:
            raise TimeoutError("Inspection time limit")
    check()
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    check()
    progress(20)
    if len(raw) > limit:
        raise ValueError('File exceeds inspection budget (16 MiB)')
    for encoding in ('utf-8-sig', 'cp1254'):
        try:
            content = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError('Unsupported encoding')
    if not content.strip() or '\x00' in content:
        raise ValueError('Empty or invalid text')
    try:
        dialect = csv.Sniffer().sniff(content[:8192], delimiters=',;\t|')
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ','
    reader = csv.reader(io.StringIO(content, newline=''), delimiter=delimiter, strict=True)
    names = next(reader, [])
    if not names or any(not n.strip() for n in names) or len(set(names)) != len(names):
        raise ValueError('Invalid or duplicate column names')
    if len(names) > 256:
        raise ValueError('Column budget exceeded')
    missing = [0] * len(names)
    nonfinite = missing.copy()
    numeric = [True] * len(names)
    observed = missing.copy()
    seen: set[tuple[str, ...]] = set()
    preview = []
    records = []
    count = duplicates = 0
    total_lines = max(1, content.count("\n") + 1)
    for row in reader:
        if len(row) != len(names):
            raise ValueError(f'Invalid record width at line {reader.line_num}')
        count += 1
        if count % 128 == 0:
            check()
            progress(min(95, 20 + int(75 * reader.line_num / total_lines)))
        if count > 100000:
            raise ValueError('Row budget exceeded (100000)')
        key = tuple(row)
        if retain_records:
            records.append(key)
        duplicates += int(key in seen)
        seen.add(key)
        if count <= 100:
            preview.append([v[:512] for v in row])
        for i, value in enumerate(row):
            if not value.strip():
                missing[i] += 1
                continue
            observed[i] += 1
            try:
                if not math.isfinite(float(value)):
                    nonfinite[i] += 1
            except ValueError:
                numeric[i] = False
    if not count:
        raise ValueError('No data records')
    check()
    progress(100)
    return dict(**({"records": records} if retain_records else {}), sha256=hashlib.sha256(raw).hexdigest(), encoding=encoding,
                delimiter=delimiter, rows=count, columns=names, missing=missing,
                nonfinite=nonfinite, duplicates=duplicates, preview=preview,
                types=['numeric' if n and o else 'text' if o else 'empty' for n,o in zip(numeric, observed)],
                scope='exploratory_full_data', bytes=len(raw))
