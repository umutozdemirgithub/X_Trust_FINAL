"""Advanced index-only validation; no fitting or outer holdout access."""
import random
from xtrust.science.validation import related_groups, timestamp_values


def advanced_plan(records, prepared, mode, k, seed, timestamp, gap, repeats, window):
    if not 2 <= k <= 10 or not 0 <= seed <= 2147483647 or not 0 <= gap <= 1000 or not 2 <= repeats <= 20:
        raise ValueError('Invalid advanced validation configuration')
    m = prepared.manifest
    cols = m['source_columns']
    target = cols.index(m['target'])
    group = cols.index(m['group_column']) if m.get('group_column') is not None else -1
    ts = cols.index(m['timestamp_column']) if m.get('timestamp_column') is not None else -1
    ids = [i for i, _ in prepared.partitions['train']]
    rows = [records[i-1] for i in ids]
    n = len(ids)
    dropped = set(m.get('excluded_features', [])) | {s['column'] for s in m['pipeline_spec'] if s['method']=='drop'}
    features = [i for i in range(len(cols)) if i not in (target, group, ts) and i not in dropped]
    if not features:
        raise ValueError('No retained features')
    groups = related_groups(rows, features, group)
    rng = random.Random(seed)
    if n * (n if mode=='loo' else k*k if mode=='nested' else k*repeats if mode=='repeated' else k) > 250000:
        raise ValueError('Validation index budget exceeded')
    if ts >= 0 and mode != 'sliding':
        raise ValueError('Temporal data requires chronological validation')
    if gap and mode != 'sliding':
        raise ValueError('Gap only supported for sliding validation')
    def fold(a,b):
        if not a or not b or set(a)&set(b):
            raise ValueError('Empty or overlapping fold')
        return dict(train_ids=[ids[i] for i in sorted(a)], validation_ids=[ids[i] for i in sorted(b)], train_count=len(a), validation_count=len(b))
    def partition(gs):
        if len(gs)<k:
            raise ValueError('Too few independent groups')
        gs=list(gs); rng.shuffle(gs); gs.sort(key=len,reverse=True)
        bins=[[] for _ in range(k)]
        for g in gs:
            bins[min(range(k),key=lambda i:len(bins[i]))].extend(g)
        universe=set(i for g in gs for i in g)
        return [(universe-set(b),b) for b in bins]
    folds=[]
    if mode=='sliding':
        if ts<0 or timestamp!=ts or m['split_mode']!='chronological':
            raise ValueError('Verified chronological split required')
        timestamp_values(rows,ts)
        width=n//(k+1); window=width-gap if window is None else window
        if type(window) is not int or window<1 or width<1:
            raise ValueError('Invalid sliding window')
        for f in range(k):
            b=n-k*width+f*width; end=b-gap
            if end-window<0: raise ValueError('Insufficient history')
            a=set(range(end-window,end)); v=set(range(b,b+width))
            if any(a.intersection(g) and v.intersection(g) for g in groups):
                raise ValueError('Sliding fold crosses related rows/groups')
            folds.append(dict(fold(a,v),gap_count=gap))
    elif mode=='stratified_group':
        if group<0: raise ValueError('Group column required')
        from sklearn.model_selection import StratifiedGroupKFold
        labels=[r[target] for r in rows]; membership=[0]*n
        for j,g in enumerate(groups):
            for i in g: membership[i]=j
        if len(set(labels))<2 or len(groups)<k: raise ValueError('Insufficient classes/groups')
        for a,b in StratifiedGroupKFold(k,shuffle=True,random_state=seed).split(rows,labels,membership):
            if set(labels[i] for i in a)!=set(labels) or set(labels[i] for i in b)!=set(labels):
                raise ValueError('Class coverage unavailable in grouped folds')
            folds.append(fold(a.tolist(),b.tolist()))
    elif mode=='loo':
        if any(len(g)!=1 for g in groups): raise ValueError('LOO would split related rows/groups')
        folds=[fold(set(range(n))-{i},[i]) for i in range(n)]
    elif mode=='monte_carlo':
        if len(groups)<2: raise ValueError('Too few independent groups')
        for _ in range(k):
            gs=list(groups);rng.shuffle(gs); cut=max(1,min(len(gs)-1,round(len(gs)*.2)))
            folds.append(fold([i for g in gs[cut:] for i in g],[i for g in gs[:cut] for i in g]))
    else:
        for rep in range(repeats if mode=='repeated' else 1):
            for a,b in partition(groups):
                item=fold(a,b)
                if mode=='repeated': item['repeat']=rep+1
                if mode=='nested': item['inner_folds']=[fold(x,y) for x,y in partition([g for g in groups if set(g)<=a])]
                folds.append(item)
    for i,f in enumerate(folds,1): f['fold']=i
    return dict(schema='xtrust-validation-plan-v1',source_sha256=m['source_sha256'],outer_training_rows=n,mode=mode,k=k,repeats=repeats,window=window,seed=seed,gap=gap,folds=folds,outer_config={k:m.get(k) for k in ('target','group_column','timestamp_column','source_columns','split_mode','seed','requested_percent','deduplicate','pipeline_spec')},fit_status='indices_only_refit_required',outer_holdout_used=False)
