"""Portable comparison reports; CSV is a flat summary, JSON preserves evidence."""
import csv
import json
from pathlib import Path


def export_comparison(result, path):
    if result.get('kind') != 'comparison' or not result.get('rows'):
        raise ValueError('No completed comparison')
    path = Path(path)
    provenance = result.get("provenance")
    provenance_columns = ["Run ID", "Source SHA-256", "Configuration SHA-256", "Upstream preprocessing run", "Task", "Mode", "Seed"] if provenance else []
    provenance_values = [provenance["run_id"],provenance["source_sha256"],provenance["configuration_sha256"],provenance["upstream_run_id"],result["task"],result["mode"],result["seed"]] if provenance else []
    if path.suffix.lower() == '.json':
        payload = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
        with path.open('x', encoding='utf-8') as stream:stream.write(payload)
    elif path.suffix.lower() == '.csv':
        metrics = result['metrics']
        with path.open('x', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Model'] + [f'{m} ({stat})' for m in metrics for stat in ('aggregate','fold mean','fold SD')] + provenance_columns)
            for row in result['rows']:
                writer.writerow([row['model']] + [row[key].get(m) for m in metrics for key in ('values','fold_mean','fold_sd')] + provenance_values)
    elif path.suffix.lower() == '.xlsx':
        from xtrust.application.comparison_xlsx import write_xlsx
        metrics = result['metrics']
        summary = [['Model'] + [f'{m} ({stat})' for m in metrics for stat in ('aggregate','fold mean','fold SD')] + provenance_columns]
        summary += [[row['model']] + [row[key].get(m) for m in metrics for key in ('values','fold_mean','fold_sd')] + provenance_values for row in result['rows']]
        folds = [['Model','Metric','Fold','Value']]
        for metric, series in result['statistics']['distributions'].items():
            for model in series:
                folds.extend([model['model'],metric,i+1,v] for i,v in enumerate(model['values']))
        protocol = [['Task',result['task']],['Mode',result['mode']],['Seed',result['seed']],['Interpretation',result['statistics']['interpretation']]]
        if provenance:
            protocol += [[key,value] for key,value in zip(provenance_columns[:4],provenance_values[:4])]
        write_xlsx(path, {'Summary':summary,'Folds':folds,'Protocol':protocol})
    else:
        raise ValueError('Choose JSON, CSV or XLSX')
