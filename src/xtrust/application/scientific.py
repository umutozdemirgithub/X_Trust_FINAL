import json
from xtrust.science.diagnostics import quality, numeric_diagnostics
from xtrust.science.statistics import describe, correlation


def report(explorer, columns, a, b, *, scope="Full original dataset"):
    rows=explorer.records
    if not 0<=a<len(columns) or not 0<=b<len(columns): raise ValueError('Invalid column')
    stats=describe(rows,a)
    advice=[]
    if stats['missing']: advice.append('Missing values: investigate missingness mechanism; fit imputation on training data only.')
    if stats.get('iqr_outliers'): advice.append('IQR flags are exploratory; verify domain validity before removing observations.')
    if stats['invalid']: advice.append('Non-numeric values excluded from numeric statistics; verify column semantics.')
    if not stats.get('std'): advice.append('Constant or insufficient numeric observations: correlation may be undefined.')
    return json.dumps(dict(scope=scope, column=columns[a], comparison=columns[b], statistics=stats, correlation=correlation(rows,a,b), advice=advice, quality=quality(rows, columns), diagnostics=numeric_diagnostics(rows,a,b)),indent=2,ensure_ascii=False,allow_nan=False)
