"""Conservative, read-only candidate recommendations for training diagnostics."""

def missingness_advice(result, mode='smart_guided'):
    if mode not in ('automatic','smart_guided','expert'):
        raise ValueError('Unknown workflow mode')
    items=[]
    def add(code,severity,evidence,en,tr):
        items.append(dict(code=code,severity=severity,evidence=evidence,en=en,tr=tr))
    n=result['rows']
    for c in result.get('column_quality',[]):
        if not c['missing'] and not c['infinite']: continue
        e=dict(column=c['column'],missing=c['missing'],rate=c['missing_rate'],mode=mode)
        if c['infinite']:
            add('nonfinite','review',e,'Resolve infinite values separately before imputation.','İmputasyondan önce sonsuz değerleri ayrı inceleyin.')
        if not c['missing']: continue
        if c['missing']==n:
            add('all_missing','review',e,'No observed values: investigate source or an explicit domain constant; learned imputation is unsupported.','Gözlem yok: kaynağı veya alan bilgisine dayalı sabiti inceleyin; öğrenilen imputasyon desteklenmez.')
            continue
        if c['missing_rate']>=.4:
            add('high_missing','review',e,'High missingness: assess sensitivity; do not automatically drop the column.','Yüksek eksiklik: duyarlılığı değerlendirin; sütunu otomatik silmeyin.')
        if c['finite'] and not c['non_numeric'] and not c['infinite']:
            add('numeric_candidates','info',e,'Compare median and mean using training-fold validation; mean is sensitive to outliers.','Medyan ve ortalamayı eğitim fold doğrulamasıyla karşılaştırın; ortalama aykırı değerlere duyarlıdır.')
            add('multivariate_candidates','info',e,'Consider KNN or iterative imputation if suitable numeric predictors exist; Gaussian MICE is an experimental uncertainty analysis, not an integrated training option.','Uygun sayısal özellikler varsa KNN veya iteratif imputasyonu değerlendirin; Gaussian MICE deneysel belirsizlik analizidir, entegre eğitim seçeneği değildir.')
        elif not c['finite'] and not c['infinite']:
            add('categorical_candidates','info',e,'Compare mode or an explicit missing category if semantically appropriate.','Anlamsal olarak uygunsa mod veya açık eksik kategori seçeneğini karşılaştırın.')
        else:
            add('mixed_type','review',e,'Resolve mixed types before choosing an imputer.','İmputasyon seçmeden önce karışık veri tiplerini çözümleyin.')
        add('indicator_candidate','info',e,'Consider a missing indicator before imputation, only for eligible predictors.','Yalnız uygun predictor sütunlarında imputasyon öncesi eksiklik göstergesini değerlendirin.')
    if 'missing_counts' in result:
        e=dict(selected=result['selected'],indicator_p_value=result['indicator_p_value'],observed_test=result['observed_test'],mode=mode)
        p=[result['indicator_p_value'],(result['observed_test'] or {}).get('p_value')]
        if any(v is not None and v<.05 for v in p):
            add('missingness_association','review',e,'Exploratory unadjusted association: assess predictors and sensitivity; this does not identify MAR or MNAR.','Düzeltilmemiş keşifsel ilişki: predictor ve duyarlılığı inceleyin; MAR veya MNAR belirlenemez.')
        add('mechanism_unknown','info',e,'Non-significance does not establish MCAR. No automatic pipeline changes.','Anlamsız sonuç MCAR kanıtı değildir. Otomatik pipeline değişikliği yapılmaz.')
    return items
