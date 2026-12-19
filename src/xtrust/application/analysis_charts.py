"""Bounded, read-only chart descriptors from training-only analysis results."""
import math


def analysis_charts(report):
    if report.get('scope') != 'train_only':
        raise ValueError('Training-only report required')
    r=report['result']; method=report['method']; charts=[]
    def add(title, tr, kind, points, x='', y=''):
        valid=[list(p) for p in points if len(p)==2 and isinstance(p[1],(int,float)) and math.isfinite(p[1]) and (kind=='category' or isinstance(p[0],(int,float)) and math.isfinite(p[0]))]
        if not valid: return
        n=len(valid); cap=20 if kind=='category' else 1000
        if n>cap:
            valid=valid[:cap] if kind=='category' else [valid[i*(n-1)//(cap-1)] for i in range(cap)]
        charts.append(dict(title=title,tr=tr,kind=kind,points=valid,x=x,y=y,total=n))
    if method=='quality':
        add('Missing cells','Eksik hücreler','category',[(v['column'],v['missing']) for v in r['column_quality']])
    elif method=='normality':
        for key in ('qq','pp'):
            d=r.get(key,{})
            add(key.upper(),key.upper(),'scatter',zip(d.get('theoretical',[]),d.get('observed',[])),'Theoretical','Observed')
    elif method=='outliers':
        add('Anomaly counts','Aykırı değer sayıları','category',[(k,len(v)) for k,v in r['methods'].items()]+[('consensus',len(r['consensus']))])
    elif method=='vif':
        add('Finite VIF','Sonlu VIF','category',[(k,v['vif']) for k,v in r['features'].items()],y='VIF')
    elif method=='numeric':
        add('Correlation coefficients','Korelasyon katsayıları','scatter',[(i,r.get(k)) for i,k in enumerate(('pearson','spearman','kendall'),1)],'1 Pearson / 2 Spearman / 3 Kendall','r')
    elif method=='target_classification':
        add('Class counts','Sınıf sayıları','category',r['counts'].items())
    elif method=='cross_correlation':
        add('Cross-correlation','Çapraz korelasyon','scatter',[(v['lag'],v['correlation']) for v in r.get('lags',[])],'Lag','r')
    elif method=='time':
        for key in ('acf','pacf'):
            add(key.upper(),key.upper(),'scatter',enumerate(r.get(key,[])),'Lag',key.upper())
        for title,x,y in [('PSD','frequency_hz','psd'),('FFT','fft_frequency_hz','fft_magnitude')]:
            add(title,title,'line',zip(r.get(x,[]),r.get(y,[])),'Hz',title)
    elif method in ('pca','tsne','umap'):
        add(method.upper()+' projection',method.upper()+' izdüşümü','scatter',[p[:2] for p in r.get('embedding',[])],'1','2')
        for key,title,tr in [('explained_variance_ratio','Explained variance','Açıklanan varyans'),('cumulative_variance','Cumulative variance','Birikimli varyans')]:
            add(title,tr,'line',enumerate(r.get(key,[]),1),'PC','Ratio')
    elif method=='leakage':
        add('Audit findings','Denetim bulguları','category',[(k,sum(i['severity']==k for i in r['issues'])) for k in sorted({i['severity'] for i in r['issues']})])
    return charts
