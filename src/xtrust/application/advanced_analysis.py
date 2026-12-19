"""Explicit training-only exploratory analysis dispatcher."""
import json
from xtrust.application.analysis_advisor import advise, scientific_report
from xtrust.application.analysis_charts import analysis_charts
from xtrust.science.distribution import normal_distribution, anomaly_comparison
from xtrust.science.relationships import multicollinearity, numeric_relationship, categorical_relationship
from xtrust.science.target_analysis import target_summary, group_inference
from xtrust.science.time_series import time_series_analysis, lagged_relationship
from xtrust.science.feature_space import feature_space
from xtrust.science.leakage_audit import audit_leakage
from xtrust.science.diagnostics import quality
from xtrust.science.missingness import missingness
from xtrust.application.analysis_scope import training_snapshot


def advanced_analysis(records, prepared, protocol, method, a, b):
    if protocol is None:
        raise ValueError('Approved protocol required')
    audit = audit_leakage(records, prepared, protocol)
    if method == 'leakage':
        result = audit
    else:
        if any(i['kind'] in ('protocol_mismatch','partition_membership_invalid','source_shape_mismatch') for i in audit['issues']):
            raise ValueError('Invalid partition or protocol')
        m = prepared.manifest
        columns = m['source_columns']
        if not all(type(i) is int and 0 <= i < len(columns) for i in (a,b)):
            raise ValueError('Invalid column selection')
        explorer, _ = training_snapshot(records, prepared, protocol)
        rows = explorer.records
        if len(rows)>50000: raise ValueError('Analysis row budget exceeded')
        def cross():
            timestamp = m.get('timestamp_column')
            if timestamp not in columns: raise ValueError('Timestamp role required')
            t = columns.index(timestamp)
            return lagged_relationship([r[t] for r in rows], [float(r[a]) for r in rows], [float(r[b]) for r in rows])
        methods = {
            'cross_correlation': cross,
            'quality': lambda: quality(rows, columns),
            'missingness': lambda: missingness(rows, columns, a, b),
            'normality': lambda: normal_distribution(rows,a),
            'outliers': lambda: anomaly_comparison(rows,[a,b]),
            'vif': lambda: multicollinearity(rows,[a,b]),
            'numeric': lambda: numeric_relationship(rows,a,b),
            'categorical': lambda: categorical_relationship(rows,a,b),
            'inference': lambda: group_inference(rows,a,b),
            'target_regression': lambda: target_summary(rows,columns.index(m['target']),'regression'),
            'target_classification': lambda: target_summary(rows,columns.index(m['target']),'classification'),
            'time': lambda: time_series_analysis([r[a] for r in rows],[float(r[b]) for r in rows]),
            **{k: (lambda k=k: feature_space(rows,[a,b],method=k)) for k in ('pca','tsne','umap')},
        }
        if method not in methods: raise ValueError('Unknown analysis')
        result = methods[method]()
    return {'method':method,'scope':'train_only','split_id':protocol.split_id,'validation_id':protocol.validation_id,'result':result}


def advanced_json(*args):
    report = advanced_analysis(*args)
    report["charts"] = analysis_charts(report)
    report["advisor"] = advise(report)
    report["reports"] = {lang: scientific_report(report, lang) for lang in ("en", "tr")}
    return json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
