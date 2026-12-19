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

from xtrust.science.iterative_imputation import fit_iterative, numeric_rows, apply_iterative

from xtrust.science.temporal_preprocessing import TEMPORAL, normalize_temporal, apply_temporal, frequency_audit

PARTS = ("train", "validation", "test")
from xtrust.science.outlier_clipping import fit_clipping
from xtrust.science.robust_scaling import fit_robust_scale

from xtrust.science.affine_scaling import fit_affine_scale

from xtrust.science.power_transformation import fit_power_transform

from xtrust.science.quantile_transformation import fit_quantile_transform

from xtrust.science.frequency_encoding import fit_frequency
from xtrust.science.categorical_encoding import fit_categorical

from xtrust.science.target_encoding import cross_fit_target
from xtrust.science.category_guard import fit_category_guard

METHODS = {"target_encoding","frequency", "count", "quantile_uniform", "quantile_gaussian", "advanced_boxcox", "advanced_yeojohnson", "advanced_standard", "advanced_minmax", "maxabs", "winsorize", "clip_mad", "clip_zscore", "robust_mad", "robust_iqr", "mean", "median", "mode", "constant", "missing_indicator", "iterative", "standard", "minmax", "robust", "clip_iqr",
           "clip_z", "log1p", "ordinal", "onehot", "drop"} | ADVANCED | TEMPORAL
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
        if method in ("onehot","ordinal","frequency","count","target_encoding"):
            terminal.add(j)
        if method in ORDERED and mode not in ("ordered","chronological"):
            raise ValueError("Ordered fill requires ordered split and chronological input")
        if j==timestamp and method not in ("drop","ts_cyclic"):raise ValueError("Timestamp may only be dropped or calendar encoded")
        if method in TEMPORAL:
            if mode!="chronological" or timestamp in terminal or group in terminal:
                raise ValueError("Temporal steps require verified chronological split and retained time/group roles")
            if method=="ts_cyclic" and j!=timestamp or method!="ts_cyclic" and j in (timestamp,group):
                raise ValueError("Invalid temporal feature role")
            if any(s["column"]==j and s["method"] not in TEMPORAL for s in normalized):
                raise ValueError("Temporal operations must precede fitted transformations on their source feature")
            if any(s["method"] in ("bfill","interpolate") for s in normalized):
                raise ValueError("Retrospective operations cannot precede causal transformations")
        if method in ("bfill","interpolate") and any(s["method"] in TEMPORAL for s in normalized):
            raise ValueError("Retrospective operations cannot be combined with causal temporal transformations")
        spec={"column":j,"method":method}
        if method in TEMPORAL:spec=normalize_temporal({**step,"column":j})
        if method in ("onehot","ordinal","frequency","count","target_encoding") and j in (group,timestamp):raise ValueError("Protected role")
        if method in ("onehot","ordinal","frequency","count","target_encoding"):
            policy=step.get("unknown_policy","fallback")
            if policy not in ("fallback","reject"):raise ValueError("Invalid unknown policy")
            spec["unknown_policy"]=policy
        if method=="ordinal" and "order" in step:
            if not isinstance(step["order"],list):raise ValueError("Invalid ordinal order")
            spec["order"]=step["order"].copy()
        if method in ("frequency","count"):
            spec["min_count"]=step.get("min_count",1)
        if method=="target_encoding":
            if group>=0 or mode not in ("random","stratified"):
                raise ValueError("Target encoding requires IID split without groups")
            spec.update(smoothing=float(step.get("smoothing",10)),task=step.get("task","regression"))
        if method=="constant":
            value=step.get("value")
            if not isinstance(value,str) or not value.strip() or len(value)>256:raise ValueError("Invalid constant fill")
            spec["value"]=value
        if method=="iterative":
            predictors=step.get("predictors",[])
            if not isinstance(predictors,list) or not 1<=len(predictors)<=31 or any(type(v) is not int or v not in range(ncol) or v in (j,target,group,timestamp) or v in terminal for v in predictors) or len(set(predictors))!=len(predictors):
                raise ValueError("Invalid iterative predictors")
            spec["predictors"]=predictors.copy()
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
        if method in ("winsorize","clip_mad","clip_zscore","robust_mad","robust_iqr"):
            if j in (group,timestamp):raise ValueError("Protected role")
            keys={"winsorize":("lower_quantile","upper_quantile"),"clip_mad":("threshold",),"clip_zscore":("threshold",),"robust_iqr":("quantile_range",),"robust_mad":()}[method]
            for key in keys:
                if key in step:spec[key]=step[key]
        if method in ("advanced_standard","advanced_minmax","maxabs"):
            if j in (group,timestamp):raise ValueError("Protected role")
            if "feature_range" in step:
                if method != "advanced_minmax":raise ValueError("Feature range requires advanced_minmax")
                spec["feature_range"]=list(step["feature_range"])
        if method in ("advanced_boxcox","advanced_yeojohnson"):
            if j in (group,timestamp):raise ValueError("Protected role")
            if "lambda_value" in step:spec["lambda_value"]=step["lambda_value"]
        if method in ("quantile_uniform","quantile_gaussian") and j in (group,timestamp):raise ValueError("Protected role")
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
    train_original_ids=[(i,row.copy()) for i,row in parts["train"]]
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
        if method in ("onehot","ordinal","frequency","count","target_encoding"):
            guard=fit_category_guard(({"feature":v} for v in train),["feature"],policy=step["unknown_policy"])
            fit["category_guard"]=guard.provenance()
            fit["category_audit"]={key:{k:v for k,v in guard.audit({"feature":row[pos]} for _,row in rows)["feature"].items() if k.endswith("rate") or k=="total_variation"} for key,rows in parts.items() if rows}
        if method=="iterative":
            selected=[j]+step["predictors"]
            indices=[index_map[v][0] for v in selected]
            model=fit_iterative(numeric_rows([r for _,r in parts["train"]],indices))
            fit_assets[len(learned)]={"model":model,"predictors":[columns[v] for v in selected[1:]]}
            for key,rows in parts.items():
                changed[key]=apply_iterative([r for _,r in rows],indices,model,_number_text)
            fit.update(predictors=[columns[v] for v in selected[1:]],iterations=model["iterations"],converged=model["converged"])
        elif method=="knn":
            predictors=step.get("predictors",[step["predictor"]])
            if any(v in dropped or len(index_map[v])!=1 for v in predictors):
                raise ValueError("KNN predictors must remain single retained features")
            indices=[index_map[v][0] for v in predictors]
            model=fit_knn(parts,pos,indices,step["k"])
            changed,details=apply_knn(parts,pos,indices,model,_number_text)
            fit_assets[len(learned)]={**model,"predictors":[columns[v] for v in predictors]}
            fit.update(details,predictor=columns[predictors[0]],predictors=[columns[v] for v in predictors],scales=model["scales"])
        elif method in TEMPORAL:
            names=[]
            if method=="ts_cyclic":
                names=[columns[j]+"__"+step["cycle"]+"_sin",columns[j]+"__"+step["cycle"]+"_cos"]
            elif method!="ts_causal_fill":
                suffix=method.removeprefix("ts_")+("_"+str(step["window"]) if "window" in step else "")
                names=[columns[j]+"__"+suffix,columns[j]+"__"+suffix+"_available"]
            if set(names)&set(out_columns) or len(out_columns)+len(names)>MAX_COLUMNS or len(eligible)*(len(out_columns)+len(names))>MAX_CELLS:
                raise ValueError("Temporal column collision or output budget exceeded")
            changed,details=apply_temporal(parts,pos,index_map[timestamp][0],index_map[group][0] if group>=0 else None,step,_number_text)
            out_columns.extend(names)
            fit.update(details,output_columns=names,fit_scope="causal_partition_local")
        elif method in ORDERED:
            group_pos=index_map[group][0] if group>=0 and index_map[group] else None
            changed=ordered_fill(parts,pos,group_pos,method,_number_text)
            fit.update(fit_scope="partition_local",future_values=(method!="ffill"),time_basis="row_order",cross_partition=False)
        elif method=="missing_indicator":
            name=columns[j]+"__missing_indicator"
            if name in columns or name in out_columns:raise ValueError("Missing indicator name collision")
            if len(out_columns)+1>MAX_COLUMNS or len(eligible)*(len(out_columns)+1)>MAX_CELLS:raise ValueError("Missing indicator output budget exceeded")
            for key,rows in parts.items():
                for _,row in rows:row.append(str(int(not row[pos].strip())));changed[key]+=1
            out_columns.append(name)
            fit.update(output_columns=[name],fit_scope="fixed")
        elif method=="drop":
            for key,rows in parts.items():
                for _,row in rows: row.pop(pos);changed[key]+=1
            out_columns.pop(pos);shift(j,-1);index_map[j]=[]
        elif method=="target_encoding":
            from sklearn.model_selection import KFold
            n=len(train)
            if n<4:raise ValueError("Target encoding requires at least four training rows")
            folds=[(a.tolist(),b.tolist()) for a,b in KFold(n_splits=min(5,n),shuffle=True,random_state=seed).split(train)]
            y=[row[index_map[target][0]] for _,row in parts["train"]]
            oof,encoder=cross_fit_target(train,y,folds,smoothing=step["smoothing"],task=step["task"])
            fit.update(encoder.provenance(),training_transform="out_of_fold",inner_folds=len(folds))
            fit["fit_scope"]="train"
            for key,rows in parts.items():
                values=oof if key=="train" else encoder.transform(row[pos] for _,row in rows)
                for (_,row),value in zip(rows,values):row[pos]=_number_text(value);changed[key]+=1
        elif method in ("frequency","count"):
            encoder=fit_frequency(train,method,min_count=step["min_count"])
            fit.update(encoder.provenance())
            fit["fit_scope"]="train"
            for key,rows in parts.items():
                for (_,row),(value,status) in zip(rows,encoder.transform(row[pos] for _,row in rows)):
                    row[pos]=_number_text(value);changed[key]+=1
        elif method in ("onehot","ordinal"):
            order=step.get("order")
            if order is not None:
                observed={v for v in train if v.strip()}
                if len(set(order))!=len(order) or not observed.issubset(order):raise ValueError("Invalid ordinal order")
                order=[v for v in order if v in observed]
            encoder=fit_categorical(train,method,order=order)
            categories=list(encoder.categories)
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
            if method=="constant":
                fit["fill"]=step["value"]
                transform=lambda v:step["value"] if not v.strip() else v
            elif method=="mode":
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
                elif method in ("winsorize","clip_mad","clip_zscore"):
                    rule=fit_clipping(xs,method,**{k:step[k] for k in ("lower_quantile","upper_quantile","threshold") if k in step})
                    fit.update(lower=rule.lower,upper=rule.upper,n_finite=rule.n_finite,parameters=list(rule.parameters))
                    transform=lambda v: "" if number(v) is None else _number_text(min(rule.upper,max(rule.lower,number(v))))
                elif method in ("robust_mad","robust_iqr"):
                    rule=fit_robust_scale(xs,method.removeprefix("robust_"),quantile_range=step.get("quantile_range"))
                    fit.update(center=rule.center,scale=rule.scale,n_finite=rule.n_finite,quantile_range=rule.quantile_range)
                    transform=lambda v: "" if number(v) is None else _number_text((number(v)-rule.center)/rule.scale)
                elif method in ("advanced_standard","advanced_minmax","maxabs"):
                    rule=fit_affine_scale(xs,method.removeprefix("advanced_"),feature_range=step.get("feature_range"))
                    fit.update(center=rule.center,scale=rule.scale,offset=rule.offset,n_finite=rule.n_finite,feature_range=list(rule.feature_range) if rule.feature_range else None)
                    transform=lambda v: "" if number(v) is None else _number_text((number(v)-rule.center)/rule.scale+rule.offset)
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
                elif method in ("quantile_uniform","quantile_gaussian"):
                    rule=fit_quantile_transform(xs,method.removeprefix("quantile_"))
                    fit.update(knots=list(rule.knots),probabilities=list(rule.probabilities),n_finite=rule.n_finite)
                    transform=lambda v: "" if number(v) is None else _number_text(rule.transform([v])[0])
                elif method in ("advanced_boxcox","advanced_yeojohnson"):
                    rule=fit_power_transform(xs,method.removeprefix("advanced_"),lmbda=step.get("lambda_value"))
                    fit.update(lambda_value=rule.lmbda,n_finite=rule.n_finite,optimized=rule.optimized)
                    transform=lambda v: "" if number(v) is None else _number_text(rule.transform([v])[0])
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
    from xtrust.science.imputation_policy import imputation_policy
    advice_features=[j for j in feature_indices if j not in (group,identifier_column)]
    raw_policy=imputation_policy(train_original,columns,advice_features,'smart_guided')
    advisor=[dict(column=v['column'],method=v['method'],reason='original training feature',blank_train=v['missing']) for v in raw_policy['suggestions']]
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
              "related_groups":group_count,"cross_partition_raw_groups":0,"fit_scope":"train_only" if not any(s["method"] in (ORDERED | TEMPORAL) for s in normalized) else "train_fit_and_partition_local_ordered",
              "identifier_column":columns[identifier_column] if identifier_column>=0 else None,"excluded_features":excluded,"source_columns":columns,"output_columns":out_columns,"target_output_index":target_out,
              "missing_feature_cells":missing,"before_missing_feature_cells":before_missing,"advisor_train_only":advisor[:32],"class_counts":class_counts,"retrospective_future_values":retrospective,"fitted_exportable":not any(s["method"] in (ORDERED | TEMPORAL) for s in normalized),"pipeline_spec":normalized,"leakage_flags":leakage_flags[:32],"validation_advice":validation_advice,"train_distributions":distributions,"train_blank_by_feature":quality,"nonfinite_feature_tokens":nonfinite,"steps":learned,
              "warnings":["Raw retained-feature and optional group isolation only; not a guarantee against all forms of leakage.",
                          "Ordered mode assumes input row order is chronological; timestamps are not verified.",
                          "Numeric transforms treat non-finite or nonnumeric cells as missing; review residual missing counts.",
                          "Ordinal codes are arbitrary category indices, not measured rank.","Ordered backward fill and interpolation use future values within each partition; retrospective analysis only, not forecasting." ]}
    # Explicit lineage rather than inferring a relationship from name prefixes.
    # index_map tracks replaced columns; appended outputs are recorded by the
    # transformation report. Resolve final indices after all removals/expansions.
    lineage=[]
    for j,name in enumerate(columns):
        role=("target" if j==target else "group" if j==group else "timestamp" if j==timestamp
              else "identifier" if j==identifier_column else "excluded" if j in excluded else "predictor")
        steps_for=[(spec,fit) for spec,fit in zip(normalized,learned) if spec["column"]==j]
        primary=[out_columns[i] for i in index_map[j]]
        generated=[v for spec,fit in steps_for for v in fit.get("output_columns",[]) if v in out_columns and v not in primary]
        lineage.append(dict(source_index=j,source=name,role=role,primary_outputs=primary,
                            derived_outputs=list(dict.fromkeys(generated)),methods=[sp["method"] for sp,_ in steps_for]))
    manifest["source_output_lineage"]=lineage
    eligible_advice=[j for j in feature_indices if j not in (group,identifier_column) and not any(s['column']==j for s in normalized)]
    manifest['imputation_policies']={m:imputation_policy(train_original,columns,eligible_advice,m) for m in ('automatic','smart_guided','expert')}
    from xtrust.science.outlier_policy import outlier_policy
    manifest["outlier_policies"]={m:outlier_policy(train_original,columns,eligible_advice,m) for m in ("automatic","smart_guided","expert")}
    from xtrust.science.missingness_graphics import paired_graphics
    if len(train_original_ids)<=50000 and len(columns)<=512:
        manifest["missingness_graphics"]=paired_graphics(train_original_ids,parts["train"],columns,out_columns,[j for j in feature_indices if j not in (group,identifier_column)])
    from xtrust.science.encoding_advisor import encoding_advisor, comparison_histogram
    encoding_features=[j for j in eligible_advice if j not in (target,group,timestamp,identifier_column)]
    manifest["encoding_policies"]={m:encoding_advisor(train_original,columns,encoding_features,m) for m in ("automatic","smart_guided","expert")}
    graphics=[]
    if len(train_original_ids)<=50000:
        originals=dict(train_original_ids)
        for j in feature_indices:
            if j in (target,group,timestamp,identifier_column) or len(index_map[j])!=1 or len(graphics)>=12:
                continue
            pairs=[(originals[i][j],row[index_map[j][0]]) for i,row in parts["train"] if i in originals]
            if not pairs or not any(number(a) is not None and number(b) is not None for a,b in pairs):
                continue
            try:
                histogram=comparison_histogram([a for a,b in pairs],[b for a,b in pairs])
            except ValueError:
                continue
            graphics.append(dict(column=columns[j],scope="train_only",**histogram))
    manifest["encoding_graphics"]=graphics
    if timestamp>=0:
        times=timestamp_values(train_original,timestamp)
        group_times={}
        for row,t in zip(train_original,times):
            group_times.setdefault(str(row[group]) if group>=0 else "(single)",[]).append(t)
        manifest["temporal_audit"]={"scope":"outer_train_only","series_count":len(group_times),
            "series":[{"group":g,**frequency_audit(v)} for g,v in list(group_times.items())[:50]],
            "history_policy":"partition_local; no gap/holdout bridging","timestamp_verified":True,
            "advice":"Use chronological validation; review frequency and missing grid points before selecting sample-based windows."}

    return Prepared(out_columns,parts,manifest,fit_assets)
