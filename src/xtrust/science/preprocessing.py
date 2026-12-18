"""Deterministic, read-only preprocessing. Split precedes every fitted operation."""
from collections import Counter
from dataclasses import dataclass, field
import math
import random
import statistics as st
from typing import Any

from xtrust.science.statistics import number
from xtrust.science.validation import timestamp_values
from xtrust.science.advanced_preprocessing import ADVANCED, ORDERED, fit_power, power, fit_knn, apply_knn, ordered_fill

PARTS = ("train", "validation", "test")
METHODS = {"mean", "median", "mode", "standard", "minmax", "robust", "clip_iqr",
           "clip_z", "log1p", "ordinal", "onehot", "drop"} | ADVANCED
MAX_CELLS = 2_000_000
MAX_COLUMNS = 256


@dataclass
class Prepared:
    columns: list[str]
    partitions: dict[str, list[tuple[int, list[str]]]]
    manifest: dict[str, Any]
    fit_assets: dict[int, Any] = field(default_factory=dict, repr=False)


def quantile(xs, p):
    xs = sorted(xs)
    k = (len(xs)-1)*p
    i = int(k)
    return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(k-i)


def _number_text(x):
    if not math.isfinite(x):
        raise ValueError("Transformation produced a non-finite number")
    return format(x, ".17g")


def _key(v):
    # Deterministic raw-value normalization, not a fitted statistic.
    x = number(v)
    return ("n", x) if x is not None else ("s", v.strip())


def _split(rows, feature_indices, group, mode, train_pct, val_pct, seed, target):
    n = len(rows)
    if n < 3:
        raise ValueError("At least 3 eligible rows required")
    parent = list(range(n))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a,b):
        a,b=find(a),find(b)
        if a != b:
            parent[b] = a
    seen_features, seen_groups = {}, {}
    for i,(_,row) in enumerate(rows):
        k=tuple(_key(row[j]) for j in feature_indices)
        union(i, seen_features.setdefault(k,i))
        if group >= 0:
            g = _key(row[group])
            if not row[group].strip():
                raise ValueError("Group column contains a blank value")
            union(i,seen_groups.setdefault(g,i))
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    if len(groups)<3:
        raise ValueError("Fewer than 3 independent groups; cannot create three disjoint partitions")
    ntrain=max(1,min(n-2,round(n*train_pct/100)))
    nval=max(1,min(n-ntrain-1,round(n*val_pct/100)))
    desired = [ntrain,nval,n-ntrain-nval]
    allocation=[[],[],[]]
    if mode in ("ordered","chronological"):
        allocation=[list(range(ntrain)),list(range(ntrain,ntrain+nval)),list(range(ntrain+nval,n))]
        assigned={i:k for k,part in enumerate(allocation) for i in part}
        if any(len({assigned[i] for i in indices})>1 for indices in groups.values()):
            raise ValueError("Ordered split would separate related rows; change boundaries or use grouped random split")
    elif mode=="stratified":
        by_class={}
        for indices in groups.values():
            labels={rows[i][1][target] for i in indices}
            if len(labels)!=1:raise ValueError("Stratification: related group contains mixed target labels")
            by_class.setdefault(next(iter(labels)),[]).append(indices)
        if not 2<=len(by_class)<=32:raise ValueError("Stratification requires 2–32 discrete target classes")
        rng=random.Random(seed)
        for label,individual in sorted(by_class.items()):
            if len(individual)<3:raise ValueError("Stratification needs at least three independent groups per class")
            rng.shuffle(individual)
            total=sum(map(len,individual))
            goals=[total*train_pct/100,total*val_pct/100,total*(100-train_pct-val_pct)/100]
            local=[[],[],[]]
            for k,indices in enumerate(individual):
                empty=[j for j,p in enumerate(local) if not p]
                choice=max(empty,key=lambda j:goals[j]) if len(individual)-k<=len(empty) else max(range(3),key=lambda j:(goals[j]-len(local[j]))/goals[j])
                local[choice].extend(indices)
            for j,p in enumerate(local):allocation[j].extend(p)
        for p in allocation:p.sort()
    else:
        ordered=list(groups.values())
        random.Random(seed).shuffle(ordered)
        # Whole groups only. Reserve one group for each still-empty partition.
        for index,indices in enumerate(ordered):
            empty=[j for j,p in enumerate(allocation) if not p]
            if len(ordered)-index <= len(empty):
                choice=max(empty,key=lambda j:desired[j])
            else:
                choice=max(range(3),key=lambda j:(desired[j]-len(allocation[j]))/desired[j])
            allocation[choice].extend(indices)
        for p in allocation:p.sort()
    if not all(allocation):
        raise ValueError("Empty partition")
    return {key:[rows[i] for i in allocation[j]] for j,key in enumerate(PARTS)},len(groups),desired


def prepare(records, columns, fingerprint, target, group, mode, train_pct, val_pct, seed, dedup, steps, timestamp=-1, excluded_features=None, *, fixed_fold=None, identifier_column=-1):
    """Target never transformed; group and original retained-feature keys never cross splits."""
    columns=list(columns)
    ncol=len(columns)
    if not 0<=target<ncol or group not in range(-1,ncol) or group==target:
        raise ValueError("Choose a valid target and optional distinct group column")
    if mode not in ("random","ordered","stratified","chronological") or not (1<=train_pct<=98 and 1<=val_pct and train_pct+val_pct<100):
        raise ValueError("Invalid split percentages")
    if not 0<=seed<=2147483647 or len(steps)>40:
        raise ValueError("Invalid seed or too many steps (max 40)")
    if len(records)*ncol>MAX_CELLS:
        raise ValueError("Preprocessing budget exceeded (2 million input cells)")
    if mode=="chronological":
        if timestamp not in range(ncol) or timestamp in (target,group):raise ValueError("Select a distinct timestamp column")
        if any(len(r)!=ncol for r in records):raise ValueError("Invalid record width")
        timestamp_values(records,timestamp)
    else:timestamp=-1
    excluded=list(excluded_features or [])
    if any(type(j) is not int or j not in range(ncol) or j in (target,group,timestamp) for j in excluded) or len(set(excluded))!=len(excluded):
        raise ValueError("Invalid excluded feature indices")
    if type(identifier_column) is not int or (identifier_column != -1 and identifier_column not in excluded):
        raise ValueError("Identifier must be an excluded source column")
    normalized=[]
    terminal=set(excluded)
    dropped=set(excluded)
    for step in steps:
        j,method=int(step["column"]),str(step["method"])
        if j==target or not 0<=j<ncol or method not in METHODS or j in terminal:
            raise ValueError("Invalid step: target protected; no operation after drop or encoding")
        if method=="drop":
            dropped.add(j);terminal.add(j)
        if method in ("onehot","ordinal"):
            terminal.add(j)
        if method in ORDERED and mode not in ("ordered","chronological"):
            raise ValueError("Ordered fill requires ordered split and chronological input")
        if j==timestamp and method!="drop":raise ValueError("Timestamp may only be dropped")
        spec={"column":j,"method":method}
        if method=="knn":
            predictors=[int(v) for v in step.get("predictors",[step.get("predictor",-1)])];k=int(step.get("k",5))
            if not 1<=len(predictors)<=4 or len(set(predictors))!=len(predictors) or any(v in (j,target,group,timestamp) or v not in range(ncol) or v in terminal for v in predictors) or not 1<=k<=15:
                raise ValueError("KNN requires 1–4 distinct retained numeric predictors (not target/group) and k=1–15")
            spec.update(predictor=predictors[0],k=k)
            if len(predictors)>1:spec["predictors"]=predictors
        if method in ORDERED and group in terminal:
            raise ValueError("Ordered fill needs the original group column")
        if group>=0 and j==group and method!="drop":
            raise ValueError("Group column may only be dropped, never transformed")
        normalized.append(spec)
    feature_indices=[j for j in range(ncol) if j not in (target,timestamp) and j not in dropped]
    if not feature_indices:
        raise ValueError("At least one feature must remain")
    eligible=[]
    seen=set()
    removed=0
    for index,row in enumerate(records,1):
        if len(row)!=ncol:
            raise ValueError("Invalid record width")
        if not row[target].strip() or row[target].strip().casefold() in {"nan","+nan","-nan","inf","+inf","-inf","infinity","+infinity","-infinity"}:
            raise ValueError("Blank or non-finite target; resolve labels before preprocessing")
        if dedup and tuple(row) in seen:
            removed+=1
            continue
        seen.add(tuple(row))
        eligible.append((index,list(row)))
    if fixed_fold is None:
        parts,group_count,desired=_split(eligible,feature_indices,group,mode,train_pct,val_pct,seed,target)
    else:
        # Internal validation refit: input contains ONLY this fold's raw rows, indexed locally.
        # Assert partition membership, rather than generating another random split.
        from xtrust.science.validation import related_groups
        tr,va=map(set,fixed_fold)
        all_ids={i for i,_ in eligible}
        if not tr or not va or tr & va or tr | va != all_ids:
            raise ValueError("Invalid fixed fold membership")
        groups=related_groups([r for _,r in eligible],feature_indices,group)
        if any({eligible[j][0] for j in g}&tr and {eligible[j][0] for j in g}&va for g in groups):
            raise ValueError("Related raw rows cross fixed fold")
        parts={"train":[(i,r) for i,r in eligible if i in tr],
               "validation":[(i,r) for i,r in eligible if i in va],"test":[]}
        group_count=len(groups);desired=[len(tr),len(va),0]
    train_original=[row.copy() for _,row in parts["train"]]
    before_missing={k:sum(not v.strip() for _,row in rows for i,v in enumerate(row) if i!=target) for k,rows in parts.items()}
    # Original column index -> current column positions. Encoded columns are terminal.
    index_map={i:[i] for i in range(ncol)}
    out_columns=columns.copy()
    for j in sorted(excluded, reverse=True):
        out_columns.pop(j)
        for rows in parts.values():
            for _,row in rows: row.pop(j)
        index_map[j]=[]
        for k in index_map:
            index_map[k]=[i-1 if i>j else i for i in index_map[k]]
    learned=[]
    fit_assets={}
    def shift(j, delta):
        for k,inds in index_map.items():
            if k!=j:index_map[k]=[i+delta if i>pos else i for i in inds]
    for step in normalized:
        j,method=step["column"],step["method"]
        pos=index_map[j][0]
        train=[row[pos] for _,row in parts["train"]]
        fit={"column":columns[j],"method":method,"fit_scope":"train" if method not in ("drop","log1p") else "fixed"}
        changed={key:0 for key in PARTS}
        if method=="knn":
            predictors=step.get("predictors",[step["predictor"]])
            if any(v in dropped or len(index_map[v])!=1 for v in predictors):
                raise ValueError("KNN predictors must remain single retained features")
            indices=[index_map[v][0] for v in predictors]
            model=fit_knn(parts,pos,indices,step["k"])
            changed,details=apply_knn(parts,pos,indices,model,_number_text)
            fit_assets[len(learned)]={**model,"predictors":[columns[v] for v in predictors]}
            fit.update(details,predictor=columns[predictors[0]],predictors=[columns[v] for v in predictors],scales=model["scales"])
        elif method in ORDERED:
            group_pos=index_map[group][0] if group>=0 and index_map[group] else None
            changed=ordered_fill(parts,pos,group_pos,method,_number_text)
            fit.update(fit_scope="partition_local",future_values=(method!="ffill"),time_basis="row_order",cross_partition=False)
        elif method=="drop":
            for key,rows in parts.items():
                for _,row in rows: row.pop(pos);changed[key]+=1
            out_columns.pop(pos);shift(j,-1);index_map[j]=[]
        elif method in ("onehot","ordinal"):
            categories=sorted(set(v for v in train if v.strip()))
            if not categories or len(categories)>32 or any(len(v)>256 for v in categories):
                raise ValueError(f"{columns[j]}: encoding requires 1–32 training categories, each at most 256 characters")
            lookup={v:i for i,v in enumerate(categories)}
            fit["categories"]=categories
            fit["unknown_policy"]="separate indicator" if method=="onehot" else "-1 unseen; -2 missing"
            fit["unseen"]={key:0 for key in PARTS}
            if method=="ordinal":
                for key,rows in parts.items():
                    for _,row in rows:
                        v=row[pos]
                        unseen=bool(v.strip()) and v not in lookup
                        fit["unseen"][key]+=int(unseen)
                        row[pos]=str(lookup.get(v,-1) if v.strip() else -2)
                        changed[key]+=int(row[pos]!=v)
            else:
                extra=len(categories)+2
                if len(out_columns)+extra-1>MAX_COLUMNS or len(eligible)*(len(out_columns)+extra-1)>MAX_CELLS:
                    raise ValueError("One-hot expansion exceeds output budget")
                names=[f"{columns[j]}__cat_{i+1}" for i in range(len(categories))]+[f"{columns[j]}__missing",f"{columns[j]}__unknown"]
                if set(names)&(set(out_columns)-{out_columns[pos]}):
                    raise ValueError("One-hot output column name collision")
                fit["output_columns"]=names
                for key,rows in parts.items():
                    for _,row in rows:
                        v=row[pos]
                        unseen=bool(v.strip()) and v not in lookup
                        fit["unseen"][key]+=int(unseen)
                        k=lookup.get(v,len(categories)+1) if v.strip() else len(categories)
                        encoded=["0"]*extra;encoded[k]="1"
                        row[pos:pos+1]=encoded;changed[key]+=1
                out_columns[pos:pos+1]=names;shift(j,extra-1);index_map[j]=list(range(pos,pos+extra))
        else:
            if method=="mode":
                observed=[v for v in train if v.strip()]
                if not observed:raise ValueError(f"{columns[j]}: no observed train values for mode")
                counts=Counter(observed);fill=min(counts,key=lambda v:(-counts[v],v))
                if len(fill)>256:raise ValueError("Mode value exceeds 256-character budget")
                fit["fill"]=fill
                transform=lambda v:fill if not v.strip() else v
            else:
                # Numeric methods are an explicit user choice; never infer parameters from holdout.
                xs=[x for v in train if (x:=number(v)) is not None]
                if not xs and method!="log1p":raise ValueError(f"{columns[j]}: no finite train values")
                if method in ("mean","median"):
                    fill=st.mean(xs) if method=="mean" else st.median(xs)
                    fit["fill"]=fill
                    transform=lambda v:_number_text(fill) if number(v) is None else v
                elif method in ("standard","minmax","robust"):
                    if method=="standard":center,scale=st.mean(xs),st.pstdev(xs)
                    elif method=="minmax":center,scale=min(xs),max(xs)-min(xs)
                    else:center,scale=st.median(xs),quantile(xs,.75)-quantile(xs,.25)
                    if not math.isfinite(center) or not math.isfinite(scale):
                        raise ValueError("Non-finite fitted scale")
                    fit.update(center=center,scale=scale if scale else 1.0,constant=not bool(scale))
                    transform=lambda v: "" if number(v) is None else _number_text((number(v)-center)/(scale or 1.0))
                elif method in ("clip_iqr","clip_z"):
                    if method=="clip_iqr":
                        q1,q3=quantile(xs,.25),quantile(xs,.75)
                        lo,hi=q1-1.5*(q3-q1),q3+1.5*(q3-q1)
                    else:
                        mu,sd=st.mean(xs),st.pstdev(xs);lo,hi=mu-3*sd,mu+3*sd
                    if not math.isfinite(lo) or not math.isfinite(hi):
                        raise ValueError("Non-finite fitted limits")
                    fit.update(lower=lo,upper=hi)
                    transform=lambda v:"" if number(v) is None else _number_text(min(hi,max(lo,number(v))))
                elif method in ("boxcox","yeojohnson"):
                    lam=fit_power(xs,method)
                    fit.update(lambda_value=lam,search="profile likelihood grid [-2,2], step 0.1")
                    transform=lambda v: "" if number(v) is None else _number_text(power(number(v),lam,method))
                elif method=="log1p":
                    def transform(v):
                        x=number(v)
                        if x is None:return ""
                        if x<=-1:raise ValueError(f"{columns[j]}: log1p requires x > -1 in every partition")
                        return _number_text(math.log1p(x))
                else:raise ValueError("Unsupported method")
            for key,rows in parts.items():
                for _,row in rows:
                    old=row[pos];new=transform(old);row[pos]=new;changed[key]+=int(old!=new)
        fit["changed_cells_or_rows"]=changed;learned.append(fit)
    target_out=index_map[target][0]
    # Audit counts use actual output values; no learned statistics from holdout.
    missing={k:sum(not v.strip() for _,row in rows for i,v in enumerate(row) if i!=target_out) for k,rows in parts.items()}
    nonfinite_tokens={"nan","+nan","-nan","inf","+inf","-inf","infinity","+infinity","-infinity"}
    nonfinite={k:sum(v.strip().casefold() in nonfinite_tokens for _,row in rows for i,v in enumerate(row) if i!=target_out) for k,rows in parts.items()}
    def distribution(values):
        xs=sorted(x for v in values if (x:=number(v)) is not None)
        if not xs:return {}
        lo,hi=xs[0],xs[-1]
        span=hi-lo
        if not math.isfinite(span):return {}
        k=min(16,max(1,math.ceil(math.sqrt(len(xs))))) if span else 1
        counts=[0]*k
        for x in xs:counts[min(k-1,int((x-lo)/span*k)) if span else 0]+=1
        return {"hist":[[lo+span*i/k,n] for i,n in enumerate(counts)],"end":hi,"constant":not bool(span),
                "box":[[0,v] for v in (lo,quantile(xs,.25),quantile(xs,.5),quantile(xs,.75),hi)],"n":len(xs)}
    distributions=[]
    quality=[]
    for j,name in enumerate(columns):
        if j==target:continue
        raw=[row[j] for row in train_original]
        after=[row[index_map[j][0]] for _,row in parts["train"]] if len(index_map[j])==1 else []
        if len(quality)<16:quality.append({"column":name,"before":sum(not v.strip() for v in raw),"after":sum(not v.strip() for v in after) if after else None})
        if len(distributions)<12 and after and any(number(v) is not None for v in raw):
            before_d,after_d=distribution(raw),distribution(after)
            if before_d and after_d:distributions.append({"column":name,"before":before_d,"after":after_d})
    advisor=[]
    for j,name in enumerate(columns):
        if j==target or j==group:continue
        values=[r[j] for r in train_original]
        finite=sum(number(v) is not None for v in values)
        blanks=sum(not v.strip() for v in values)
        if blanks and finite==len(values)-blanks and finite:
            advisor.append({"column":name,"method":"median","reason":"numeric training values with blank cells","blank_train":blanks})
        elif blanks and finite==0 and any(v.strip() for v in values):
            advisor.append({"column":name,"method":"mode","reason":"categorical training values with blank cells","blank_train":blanks})
    leakage_flags=[]
    for j,name in enumerate(columns):
        if j in (target,group,timestamp) or j in dropped:continue
        if all(_key(r[j])==_key(r[target]) for r in train_original):
            leakage_flags.append({"column":name,"kind":"exact_target_copy"})
        elif len(train_original)>=5 and len({_key(r[j]) for r in train_original})==len(train_original):
            leakage_flags.append({"column":name,"kind":"unique_feature_review"})
    labels={r[target] for r in train_original}
    validation_advice="walk" if mode=="chronological" else "group" if group>=0 else "stratified" if 2<=len(labels)<=32 and all(number(v) is None for v in labels) else "kfold"
    class_counts={k:dict(sorted(Counter(row[target_out] for _,row in rows).items())) for k,rows in parts.items()} if mode=="stratified" else {}
    retrospective=any(s["method"] in ("bfill","interpolate") for s in normalized)
    manifest={"schema":"xtrust-preprocessing-v1","source_sha256":fingerprint,"target":columns[target],"group_column":columns[group] if group>=0 else None,
              "split_mode":mode,"timestamp_column":columns[timestamp] if timestamp>=0 else None,"timestamps_verified":timestamp>=0,"seed":seed,"requested_percent":[train_pct,val_pct,100-train_pct-val_pct],
              "requested_counts":desired,"counts":{k:len(v) for k,v in parts.items()},"source_rows":len(records),
              "eligible_rows":len(eligible),"removed_exact_duplicates":removed,"deduplicate":bool(dedup),
              "related_groups":group_count,"cross_partition_raw_groups":0,"fit_scope":"train_only" if not any(s["method"] in ORDERED for s in normalized) else "train_fit_and_partition_local_ordered",
              "identifier_column":columns[identifier_column] if identifier_column>=0 else None,"excluded_features":excluded,"source_columns":columns,"output_columns":out_columns,"target_output_index":target_out,
              "missing_feature_cells":missing,"before_missing_feature_cells":before_missing,"advisor_train_only":advisor[:32],"class_counts":class_counts,"retrospective_future_values":retrospective,"fitted_exportable":not any(s["method"] in ORDERED for s in normalized),"pipeline_spec":normalized,"leakage_flags":leakage_flags[:32],"validation_advice":validation_advice,"train_distributions":distributions,"train_blank_by_feature":quality,"nonfinite_feature_tokens":nonfinite,"steps":learned,
              "warnings":["Raw retained-feature and optional group isolation only; not a guarantee against all forms of leakage.",
                          "Ordered mode assumes input row order is chronological; timestamps are not verified.",
                          "Numeric transforms treat non-finite or nonnumeric cells as missing; review residual missing counts.",
                          "Ordinal codes are arbitrary category indices, not measured rank.","Ordered backward fill and interpolation use future values within each partition; retrospective analysis only, not forecasting." ]}
    return Prepared(out_columns,parts,manifest,fit_assets)
