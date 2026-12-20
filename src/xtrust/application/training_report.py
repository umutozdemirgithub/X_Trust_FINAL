"""Read-only, verified validation report for Training Studio exports."""
from xtrust.application.training_receipt import verify_receipt
from statistics import mean, stdev
from math import isfinite


def _fold_summary(folds):
    summary = {}
    for key in sorted(set().union(*(f['metrics'] for f in folds))):
        values = [f['metrics'].get(key) for f in folds]
        valid = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)]
        summary[key] = dict(n=len(valid), missing=len(values)-len(valid),
                            mean=mean(valid) if valid else None,
                            sample_std=stdev(valid) if len(valid)>1 else None)
    return summary


def training_report(receipt, *context):
    result = verify_receipt(receipt, *context)
    events = result['telemetry']
    return {
        'schema': 'xtrust-training-report-v1',
        'receipt_sha256': receipt['sha256'],
        'scope': 'validation_only',
        'scientific_audit_approval': result.get('scientific_audit_approval'),
        'outer_test_used': False,
        'outer_validation_used': False,
        'configuration_sha256': result['configuration_sha256'],
        'membership_sha256': result['membership_sha256'],
        'source_sha256': result['configuration']['source'],
        'pipeline_id': result['configuration']['pipeline_id'],
        'task': result['configuration']['task'],
        'validation_plan': result['configuration']['plan'],
        'aggregation': 'unweighted_fold_mean_and_sample_std_not_confidence_interval',
        'completed_folds': events[-1]['completed_folds'],
        'elapsed_seconds': events[-1]['elapsed_seconds'],
        'sampled_peak_rss_bytes': max(e['rss_bytes'] for e in events),
        'resource_sampling': 'fold_boundaries',
        'models': [dict(model=r['model'], parameters=r['parameter'],
                        metric_summary=_fold_summary(r['folds']),
                        folds=[dict(fold=f['fold'], metrics=f['metrics'],
                                    fit_ms=f['fit_ms'], predict_ms=f['predict_ms'])
                               for f in r['folds']]) for r in result['results']],
    }


def export_training_report(path, receipt, *context):
    """Export verified JSON without overwriting an existing report."""
    import json
    from pathlib import Path

    report = training_report(receipt, *context)
    data = json.dumps(report, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(data + '\n')
    return report
