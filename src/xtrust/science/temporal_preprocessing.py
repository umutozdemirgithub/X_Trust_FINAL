"""G09 temporal transformations with explicit, strictly causal information sets.

Indices are preserved. History never crosses partitions or series segments.
The zero placeholder is always accompanied by a separate availability mask.
"""
from collections import Counter, deque, defaultdict
from datetime import datetime, timezone, timedelta
import math
import statistics
from xtrust.science.statistics import number
from xtrust.science.validation import timestamp_values, key

TEMPORAL = frozenset(("ts_lag", "ts_rolling_mean", "ts_rolling_std", "ts_expanding_mean", "ts_causal_fill", "ts_cyclic"))
HISTORY = frozenset(TEMPORAL - {"ts_cyclic"})
WINDOWED = frozenset(("ts_lag", "ts_rolling_mean", "ts_rolling_std"))
CYCLES = ("hour", "weekday", "month")


def normalize_temporal(spec):
    method = spec["method"]
    if method not in TEMPORAL:
        raise ValueError("Unknown temporal operation")
    allowed = {"column", "method"}
    out = {"column": spec["column"], "method": method}
    if method in WINDOWED:
        allowed.add("window")
        w = spec.get("window", 3)
        if type(w) not in (int, float) or not float(w).is_integer() or not 1 <= w <= 256:
            raise ValueError("Temporal window must be an integer in 1–256")
        if method == "ts_rolling_std" and w < 2:
            raise ValueError("Rolling sample SD requires at least two prior observations")
        out["window"] = int(w)
    if method == "ts_cyclic":
        allowed.add("cycle")
        cycle = spec.get("cycle", "hour")
        if cycle not in CYCLES:
            raise ValueError("Unknown calendar cycle")
        out["cycle"] = cycle
    if set(spec) - allowed:
        raise ValueError("Unexpected temporal parameter")
    return out


def sorted_records(records, timestamp, group=-1):
    """Explicit preview of chronological sorting, never mutates source or split IDs.

    Returns (original 1-based ID, row copy). Duplicate timestamp values within
    a series, invalid timestamps, and mixed aware/naive input are rejected.
    Ties across different series are allowed here, not in global split engine.
    """
    if not records or len(records)>50000 or type(timestamp) is not int or type(group) is not int or timestamp < 0 or group == timestamp or group < -1:
        raise ValueError("Invalid temporal sort roles or row budget")
    groups=defaultdict(list)
    aware=None
    for i,row in enumerate(records,1):
        if timestamp>=len(row) or group>=len(row):
            raise ValueError("Invalid temporal sort roles")
        t=timestamp_values([row],timestamp)[0]
        flag=t.tzinfo is not None
        if aware is not None and aware!=flag:
            raise ValueError("Mixed timezone-aware and naive timestamps")
        aware=flag
        if group>=0 and not row[group].strip():raise ValueError("Blank group")
        g=key(row[group]) if group>=0 else ("single","")
        groups[g].append((t,i,list(row)))
    out=[]
    for values in groups.values():
        values.sort(key=lambda v:v[0])
        if any(a[0]==b[0] for a,b in zip(values,values[1:])):
            raise ValueError("Duplicate timestamp within series")
        out.extend(values)
    out.sort(key=lambda v:(v[0],v[1]))
    return [(i,row) for _,i,row in out]


def frequency_audit(times):
    if len(times)<2:
        return {"count":len(times),"regular":False,"interval_seconds":None,"candidate_interval_seconds":None,"missing_grid_points":None}
    diffs=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
    if any(d<=0 for d in diffs):
        raise ValueError("Time must strictly increase per series")
    counts=Counter(diffs); interval=min(counts,key=lambda d:(-counts[d],d))
    regular=len(counts)==1
    multiples=[d/interval for d in diffs]
    aligned=all(abs(v-round(v))<1e-8 for v in multiples)
    return {"count":len(times),"regular":regular,"interval_seconds":interval if regular else None,
            "candidate_interval_seconds":interval,"matching_interval_fraction":counts[interval]/len(diffs),
            "missing_grid_points":sum(round(v)-1 for v in multiples) if aligned else None,
            "min_interval_seconds":min(diffs),"max_interval_seconds":max(diffs)}


def calendar_values(t,cycle):
    # Aware timestamps normalized to UTC by timestamp_values.
    if cycle=="hour":
        phase=(t.hour+t.minute/60+t.second/3600+t.microsecond/3.6e9)/24
    elif cycle=="weekday":phase=t.weekday()/7
    else:phase=(t.month-1)/12
    return math.sin(2*math.pi*phase),math.cos(2*math.pi*phase)


def apply_temporal(parts, pos, time_pos, group_pos, spec, fmt):
    """Apply one temporal step in-place to copied partition rows only.

    Strictly previous observations, sample-based windows; no target accesses.
    Missing historical values fail the availability check. Expanding means use
    past finite values only. Causal fill never propagates across partitions.
    """
    method=spec["method"]; win=spec.get("window",1)
    counts={}; changed={}; audit={}
    for part,rows in parts.items():
        changed[part]=0; counts[part]=0
        times=timestamp_values([r for _,r in rows],time_pos) if rows else []
        histories={}; by_group=defaultdict(list)
        for (_,row),t in zip(rows,times):
            g=key(row[group_pos]) if group_pos is not None else ("single","")
            by_group[g].append(t)
            if method=="ts_cyclic":
                row.extend(fmt(v) for v in calendar_values(t,spec["cycle"]));changed[part]+=2
                continue
            history=histories.setdefault(g,{"recent":deque(maxlen=win),"total":0.,"n":0,"last":None})
            current=number(row[pos])
            recent=history["recent"]
            if method=="ts_causal_fill":
                if current is None and history["last"] is not None:
                    row[pos]=fmt(history["last"]);changed[part]+=1
                elif current is None:counts[part]+=1
            else:
                value=None
                if method=="ts_lag" and len(recent)==win:value=recent[0]
                elif method in ("ts_rolling_mean","ts_rolling_std") and len(recent)==win and all(v is not None for v in recent):
                    value=statistics.mean(recent) if method=="ts_rolling_mean" else statistics.stdev(recent)
                elif method=="ts_expanding_mean" and history["n"]:
                    value=history["total"]/history["n"]
                if value is not None and not math.isfinite(value):raise ValueError("Temporal aggregate overflow")
                row.extend([fmt(value) if value is not None else "0","1" if value is not None else "0"])
                counts[part]+=int(value is None);changed[part]+=2
            recent.append(current)
            if current is not None:
                history["last"]=current;history["total"]+=current;history["n"]+=1
        if part=="train":
            audits=[frequency_audit(v) for v in by_group.values()]
            audit={"series_count":len(audits),"series":audits[:50],"truncated":len(audits)>50}
    return changed,{"unavailable":counts,"history_scope":"partition_and_group_local","strictly_past":method!="ts_cyclic",
                    "warmup":"zero_with_availability_indicator" if method not in ("ts_cyclic","ts_causal_fill") else "unfilled_if_no_history" if method=="ts_causal_fill" else "not_applicable",
                    "frequency_train_only":audit,"sample_based":True,"cross_partition":False,"future_values":False}


def causal_resample(rows, timestamp, predictors, *, interval_seconds, group=-1, reducer="mean"):
    """Explicit feature-only downsampling; bins are right-closed and timestamped
    at the right edge, with original contributor IDs. No empty bins or labels
    are synthesized. Caller must supply one approved partition only.
    """
    if type(interval_seconds) is not int or not 1<=interval_seconds<=31_536_000 or reducer not in ("mean","last","sum"):
        raise ValueError("Invalid resampling interval or reducer")
    if not predictors or len(set(predictors))!=len(predictors) or timestamp in predictors or group in predictors or any(type(i) is not int or i<0 for i in predictors):
        raise ValueError("Resampling requires distinct feature columns")
    if len(rows)>50000 or len(rows)*len(predictors)>500000:
        raise ValueError("Temporal resampling budget exceeded")
    ordered=sorted_records(rows,timestamp,group)
    bins={}
    for source,row in ordered:
        t=timestamp_values([row],timestamp)[0]
        epoch=datetime(1970,1,1,tzinfo=timezone.utc if t.tzinfo is not None else None)
        delta=t-epoch
        micros=(delta.days*86400+delta.seconds)*1_000_000+delta.microseconds
        tick=interval_seconds*1_000_000; edge=-(-micros//tick)*tick
        g=key(row[group]) if group>=0 else None
        bucket=bins.setdefault((edge,g),{"ids":[],"values":[[] for _ in predictors],"epoch":epoch})
        bucket["ids"].append(source)
        for i,j in enumerate(predictors):
            if j>=len(row):raise ValueError("Invalid feature index")
            val=number(row[j])
            if val is not None:bucket["values"][i].append(val)
    result=[]
    for (edge,g),bucket in bins.items():
        vals=[None if not v else statistics.mean(v) if reducer=="mean" else v[-1] if reducer=="last" else sum(v) for v in bucket["values"]]
        if any(v is not None and not math.isfinite(v) for v in vals):raise ValueError("Resampling overflow")
        result.append({"timestamp":(bucket["epoch"]+timedelta(microseconds=edge)).isoformat(),"group":g[1] if g is not None else None,"values":vals,"source_ids":bucket["ids"]})
    return {"interval_seconds":interval_seconds,"reducer":reducer,"closed":"right","label":"right","rows":result,"empty_bins_synthesized":False,"target_aggregated":False}
