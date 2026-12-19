"""Deterministic validation indices on raw outer-training records; no model fitting."""
from datetime import datetime, timezone
from collections import Counter
import random
import re
from xtrust.science.statistics import number

def timestamp_values(records,index):
    if index<0:raise ValueError("Choose an ISO-8601 timestamp column")
    times=[];aware=None
    for row in records:
        text=row[index].strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})?)?",text):
            raise ValueError("ISO-8601 date/time required")
        try:t=datetime.fromisoformat(text.replace("Z","+00:00"))
        except ValueError as exc:raise ValueError("Invalid ISO-8601 timestamp") from exc
        flag=t.tzinfo is not None
        if aware is not None and flag!=aware:raise ValueError("Mixed timezone-aware and naive timestamps")
        aware=flag
        if flag:t=t.astimezone(timezone.utc)
        if times and t<=times[-1]:raise ValueError("Timestamps must strictly increase (strictly increasing order required); duplicate/reversed timestamps rejected")
        times.append(t)
    return times

def key(v):
    x=number(v);return ("n",x) if x is not None else ("s",v.strip())

def related_groups(rows,features,group):
    p=list(range(len(rows)));seen={};gseen={}
    def find(i):
        while p[i]!=i:p[i]=p[p[i]];i=p[i]
        return i
    def union(i,j):
        i,j=find(i),find(j)
        if i!=j:p[j]=i
    for i,r in enumerate(rows):
        k=tuple(key(r[j]) for j in features)
        union(i,seen.setdefault(k,i))
        if group>=0:
            if not r[group].strip():raise ValueError("Blank group")
            union(i,gseen.setdefault(key(r[group]),i))
    out={}
    for i in range(len(rows)):out.setdefault(find(i),[]).append(i)
    return list(out.values())

def plan_validation(records,prepared,mode,k,seed,timestamp=-1,gap=0, *, repeats=3, window=None):
    """Only original outer train row IDs; fold-specific preprocessing must later be refitted."""
    from xtrust.science.temporal_preprocessing import TEMPORAL
    if any(s["method"] in TEMPORAL for s in prepared.manifest.get("pipeline_spec",[])) and mode not in ("walk","sliding"):
        raise ValueError("Temporal preprocessing requires walk-forward or sliding validation")
    if mode in ("stratified_group", "sliding", "nested", "monte_carlo", "loo", "repeated"):
        from xtrust.science.advanced_validation import advanced_plan
        return advanced_plan(records, prepared, mode, k, seed, timestamp, gap, repeats, window)
    if mode not in ("kfold","stratified","group","walk") or not 2<=k<=10 or not 0<=gap<=1000 or not 0<=seed<=2147483647:raise ValueError("Invalid CV configuration")
    m=prepared.manifest;cols=m["source_columns"];target=cols.index(m["target"])
    group=cols.index(m["group_column"]) if m["group_column"] is not None else -1
    if mode=="group" and group<0:raise ValueError("Group K-Fold requires an outer group column")
    ids=[i for i,_ in prepared.partitions["train"]]
    if len(ids)*k>250000:raise ValueError("Validation index budget exceeded")
    rows=[records[i-1] for i in ids];n=len(rows)
    dropped=set(m.get("excluded_features", [])) | {s["column"] for s in m["pipeline_spec"] if s["method"]=="drop"}
    if timestamp==target or timestamp>=len(cols) or timestamp < -1:raise ValueError("Invalid timestamp column")
    outer_timestamp=cols.index(m["timestamp_column"]) if m.get("timestamp_column") is not None else -1
    features=[j for j in range(len(cols)) if j not in (target,outer_timestamp) and j not in dropped and (mode!="walk" or j!=timestamp)]
    if not features:raise ValueError("No retained features for fold isolation")
    groups=related_groups(rows,features,group)
    rng=random.Random(seed);tests=[[] for _ in range(k)]
    if mode=="walk":
        if timestamp<0 or m["split_mode"]!="chronological" or m.get("timestamp_column")!=cols[timestamp]:raise ValueError("Walk-forward requires verified chronological outer split with the same timestamp")
        times=timestamp_values(rows,timestamp)
        if n<k+2 or n//(k+1)<=gap:raise ValueError("Too few training rows for folds/gap")
        width=n//(k+1);folds=[];start=n-k*width
        for f in range(k):
            boundary=start+f*width;tr=list(range(boundary-gap));va=list(range(boundary,boundary+width))
            if not tr or not va:raise ValueError("Empty fold")
            trset=set(tr);vaset=set(va)
            if any(trset.intersection(g) and vaset.intersection(g) for g in groups):raise ValueError("Walk-forward fold crosses related raw rows/groups")
            folds.append((tr,va))
    else:
        if len(groups)<k:raise ValueError("Fewer independent groups than requested folds")
        if mode=="stratified":
            classes={}
            for g in groups:
                labels={rows[i][target] for i in g}
                if len(labels)!=1:raise ValueError("Mixed labels in related group")
                classes.setdefault(next(iter(labels)),[]).append(g)
            if not 2<=len(classes)<=32 or any(len(v)<k for v in classes.values()):raise ValueError("Each of 2–32 classes needs at least k independent groups")
            for _,gs in sorted(classes.items()):
                rng.shuffle(gs);gs.sort(key=len,reverse=True);local=[[] for _ in range(k)]
                for g in gs:local[min(range(k),key=lambda i:(len(local[i]),len(tests[i]),i))].extend(g)
                for i,g in enumerate(local):tests[i].extend(g)
        else:
            rng.shuffle(groups);groups.sort(key=len,reverse=True)
            for g in groups:tests[min(range(k),key=lambda i:(len(tests[i]),i))].extend(g)
        folds=[]
        for va in tests:
            blocked=set(va);tr=[i for i in range(n) if i not in blocked]
            if not tr or not va:raise ValueError("Empty fold")
            folds.append((tr,sorted(va)))
    output=[]
    for i,(tr,va) in enumerate(folds,1):
        item={"fold":i,"train_ids":[ids[j] for j in tr],"validation_ids":[ids[j] for j in va],"train_count":len(tr),"validation_count":len(va)}
        if mode=="walk":item.update(gap_count=gap,unused_after=n-len(tr)-len(va)-gap,train_end=times[tr[-1]].isoformat(),validation_start=times[va[0]].isoformat(),validation_end=times[va[-1]].isoformat())
        if mode=="stratified":item["validation_class_counts"]=dict(Counter(rows[j][target] for j in va))
        output.append(item)
    return {"schema":"xtrust-validation-plan-v1","source_sha256":m["source_sha256"],"outer_training_rows":n,
            "mode":mode,"seed":seed,"gap":gap if mode=="walk" else 0,"folds":output,
            "outer_config":{"target":m["target"],"group_column":m["group_column"],"timestamp_column":m.get("timestamp_column"),"source_columns":cols,"split_mode":m["split_mode"],"seed":m["seed"],"requested_percent":m["requested_percent"],"deduplicate":m["deduplicate"],"pipeline_spec":m["pipeline_spec"]},"fit_status":"indices_only_refit_required","outer_holdout_used":False}
