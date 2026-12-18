"""Portable comparison reports; CSV is a flat summary, JSON preserves evidence."""
import csv
import json
from pathlib import Path


def export_comparison(result, path):
    if result.get('kind') != 'comparison' or not result.get('rows'):
        raise ValueError('No completed comparison')
    path = Path(path)
    if path.suffix.lower() == '.json':
        payload = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
        path.write_text(payload, encoding='utf-8')
    elif path.suffix.lower() == '.csv':
        metrics = result['metrics']
        with path.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Model'] + [f'{m} ({stat})' for m in metrics for stat in ('aggregate','fold mean','fold SD')])
            for row in result['rows']:
                writer.writerow([row['model']] + [row[key].get(m) for m in metrics for key in ('values','fold_mean','fold_sd')])
    elif path.suffix.lower() == '.xlsx':
        from xtrust.application.comparison_xlsx import write_xlsx
        metrics = result['metrics']
        summary = [['Model'] + [f'{m} ({stat})' for m in metrics for stat in ('aggregate','fold mean','fold SD')]]
        summary += [[row['model']] + [row[key].get(m) for m in metrics for key in ('values','fold_mean','fold_sd')] for row in result['rows']]
        folds = [['Model','Metric','Fold','Value']]
        for metric, series in result['statistics']['distributions'].items():
            for model in series:
                folds.extend([model['model'],metric,i+1,v] for i,v in enumerate(model['values']))
        write_xlsx(path, {'Summary':summary,'Folds':folds,'Protocol':[['Task',result['task']],['Mode',result['mode']],['Seed',result['seed']],['Interpretation',result['statistics']['interpretation']]]})
    else:
        raise ValueError('Choose JSON, CSV or XLSX')
