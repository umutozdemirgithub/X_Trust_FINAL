"""Bounded CSV inference with frozen preprocessing and exclusive output."""
import csv
import io
from pathlib import Path
import numpy as np
from xtrust.application.final_model import load_bundle, predict_raw

MAX_CSV_BYTES = 16 * 1024 * 1024
MAX_ROWS = 10000


def predict_csv(bundle_path, input_path, output_path):
    bundle = load_bundle(bundle_path)
    with Path(input_path).open('rb') as stream:
        data = stream.read(MAX_CSV_BYTES + 1)
    if len(data) > MAX_CSV_BYTES:
        raise ValueError('CSV size limit exceeded')
    reader = csv.reader(io.StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    columns = next(reader, [])
    if not columns or any(not c.strip() for c in columns) or len(set(columns)) != len(columns):
        raise ValueError('Invalid CSV header')
    rows = []
    for row in reader:
        if len(row) != len(columns) or len(rows) >= MAX_ROWS:
            raise ValueError('CSV row width or row limit exceeded')
        rows.append(row)
    if not rows:
        raise ValueError("CSV contains no data rows")
    values = np.asarray(predict_raw(bundle, columns, rows))
    if values.shape != (len(rows),):
        raise ValueError('Prediction row count mismatch')
    model = bundle["payload"]["model"]["payload"]
    classes = model.get("classes", [])
    probabilities = None
    if classes and model["model"] != "svm":
        probabilities = np.asarray(predict_raw(bundle, columns, rows, probabilities=True), dtype=float)
        if (probabilities.shape != (len(rows), len(classes))
                or not np.isfinite(probabilities).all()
                or (probabilities < 0).any() or (probabilities > 1).any()
                or not np.allclose(probabilities.sum(axis=1), 1, atol=1e-7)):
            raise ValueError("Invalid prediction probabilities")
    if not classes and not np.isfinite(values.astype(float)).all():
        raise ValueError("Nonfinite predictions")
    # Export only predictions, not source features. Neutralize spreadsheet formulas.
    def safe(value):
        if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
            return "'" + value
        return value
    with Path(output_path).open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['row', 'prediction'] + ([f'probability:{c}' for c in classes] if probabilities is not None else []))
        writer.writerows([i, safe(v)] + (probabilities[i-1].tolist() if probabilities is not None else []) for i, v in enumerate(values.tolist(), 1))
    return len(rows)
