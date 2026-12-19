"""Read-only, bilingual recommendations grounded in training-only reports."""


from xtrust.application.missingness_advisor import missingness_advice


def advise(report):
    if report.get('scope') != 'train_only':
        raise ValueError('Training-only report required')
    method, result = report['method'], report['result']
    items = []
    def add(code, severity, evidence, en, tr):
        items.append(dict(code=code, severity=severity, evidence=evidence, en=en, tr=tr))
    if method == 'quality':
        for c in result['column_quality']:
            if c['missing'] or c['infinite']:
                add('missing', 'review', {k:c[k] for k in ('column','missing','infinite')}, 'Inspect missingness and fit imputation within training folds only.', 'Eksiklikleri inceleyin; imputasyonu yalnız eğitim foldlarında fit edin.')
            if c['constant'] or c['quasi_constant']:
                add('constant', 'review', {'column':c['column']}, 'Review feature utility; do not remove automatically.', 'Özellik yararını inceleyin; otomatik silmeyin.')
    elif method == 'vif':
        for col, v in result['features'].items():
            if v['status']=='singular' or (v['vif'] is not None and v['vif']>=5):
                add('vif','review',dict(column=col, **v),'Review redundancy or regularization using validation.', 'Fazlalığı veya düzenlileştirmeyi doğrulama ile inceleyin.')
    elif method == 'target_classification' and (result.get('imbalance_ratio') or 0)>=3:
        add('imbalance','review',{'ratio':result['imbalance_ratio']},'Consider balanced metrics and fold-local resampling.', 'Dengeli metrikleri ve fold içi yeniden örneklemeyi değerlendirin.')
    elif method == 'normality' and result.get('available'):
        a=result['anderson']
        for level, critical in zip(a['significance_levels'],a['critical_values']):
            if abs(level-5)<1e-8 and a['statistic']>critical:
                add('normality','review',{'statistic':a['statistic'],'critical':critical,'alpha':.05},'Normality rejected at 5%; check assumptions of the intended method, not automatic transformation.', 'Normallik %5 düzeyinde reddedildi; otomatik dönüşüm yerine yöntem varsayımlarını inceleyin.')
    elif method == 'time':
        if not result['regular'] or result['missing_values']:
            add('sampling','review',{'regular':result['regular'],'missing':result['missing_values']},'Inspect sampling before spectral analysis; do not interpolate across partitions.', 'Spektral analizden önce örneklemeyi inceleyin; bölümler arasında interpolasyon yapmayın.')
        for name, v in result.get('stationarity',{}).items():
            if 'p' in v:
                add(name,'info',v, 'ADF null: unit root; KPSS null: stationarity. Non-rejection is not proof.', 'ADF sıfır hipotezi: birim kök; KPSS: durağanlık. Reddedilmemesi kanıt değildir.')
    elif method == 'outliers' and result.get('consensus'):
        add('outliers','review',{'count':len(result['consensus'])},'Investigate flagged observations; do not delete automatically.', 'İşaretli gözlemleri inceleyin; otomatik silmeyin.')
    elif method == 'leakage':
        for issue in result['issues']:
            add(issue['kind'],issue['severity'],issue,'Resolve critical violations before training; review statistical indicators.', 'Eğitimden önce kritik ihlalleri giderin; istatistiksel göstergeleri inceleyin.')
    if method in ('quality', 'missingness'):
        items.extend(missingness_advice(result))
    items.sort(key=lambda i: {'critical':0,'review':1,'info':2}.get(i['severity'],2))
    return items


def scientific_report(report, language='en'):
    import json
    if language not in ('en','tr'): raise ValueError('Unsupported language')
    tr=language=='tr'
    lines=['Bilimsel analiz raporu' if tr else 'Scientific analysis report', 'Method / Yöntem: '+report['method'], 'Scope / Kapsam: train_only', 'Split ID: '+report['split_id'], 'Validation ID: '+report['validation_id'], '', 'Öneriler' if tr else 'Recommendations']
    for item in advise(report):
        lines.extend([f"[{item['severity']}] {item[language]}",json.dumps(item['evidence'],ensure_ascii=False,allow_nan=False)])
    lines.extend(['', 'Keşifsel bulgular nedensellik veya veri sızıntısının yokluğunu kanıtlamaz.' if tr else 'Exploratory findings do not establish causality or absence of leakage.', '', 'Bulgular / Findings',json.dumps(report['result'],ensure_ascii=False,allow_nan=False,indent=2)])
    return '\n'.join(lines)
