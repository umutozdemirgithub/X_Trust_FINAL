"""Data-only fitted pipeline replay. No fitting, deserialization of code, or holdout learning."""
import hashlib
import json
import math
from pathlib import Path
from xtrust.science.statistics import number
from xtrust.science.advanced_preprocessing import power, ORDERED, apply_knn

from xtrust.science.iterative_imputation import apply_iterative, transform_iterative

SCHEMA="xtrust-fitted-pipeline-v1"
MAX_BYTES=16*1024*1024
MAX_CELLS=2_000_000
from xtrust.science.power_transformation import PowerTransform

from xtrust.science.quantile_transformation import QuantileTransform

from xtrust.science.frequency_encoding import FrequencyEncoder

from xtrust.science.target_encoding import TargetEncoder
from xtrust.science.category_guard import CategoryGuard

METHODS={"target_encoding","frequency","count","quantile_uniform","quantile_gaussian","advanced_boxcox","advanced_yeojohnson","advanced_standard","advanced_minmax","maxabs","winsorize","clip_mad","clip_zscore","robust_mad","robust_iqr","mean","median","mode","constant","missing_indicator","standard","minmax","robust","clip_iqr","clip_z","log1p","ordinal","onehot","drop","boxcox","yeojohnson","knn","iterative"}


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def fmt(value):
    if not math.isfinite(value):raise ValueError("Non-finite transformed value")
    return format(value,".17g")


def _finite(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError("Invalid fitted numeric parameter")
    return float(x)


def _strings(x,limit=256):
    if not isinstance(x,list) or len(x)>limit or any(not isinstance(v,str) or not v.strip() or len(v)>512 for v in x) or len(set(x))!=len(x):
        raise ValueError("Invalid fitted column/category list")
    return x


def from_prepared(prepared):
    m=prepared.manifest
    from xtrust.science.temporal_preprocessing import TEMPORAL
    if any(s["method"] in (ORDERED | TEMPORAL) for s in m["steps"]):
        raise ValueError("Ordered or temporal transformations cannot be exported as a stateless fitted pipeline")
    steps=[]
    for i,(spec,learned) in enumerate(zip(m["pipeline_spec"],m["steps"])):
        method=spec["method"]; item={"column":m["source_columns"][spec["column"]],"method":method}
        for key in ("fill","center","scale","lower","upper","lambda_value","categories","output_columns"):
            if key in learned:item[key]=learned[key]
        if method in ("advanced_standard","advanced_minmax","maxabs"):
            item.update({k:learned[k] for k in ("offset","n_finite","feature_range")})
        if method in ("advanced_boxcox","advanced_yeojohnson"):
            item.update({k:learned[k] for k in ("n_finite","optimized")})
        if method in ("quantile_uniform","quantile_gaussian"):
            item.update({k:learned[k] for k in ("knots","probabilities","n_finite")})
        if "category_guard" in learned:item["category_guard"]=learned["category_guard"]
        if method=="target_encoding":
            item.update({k:learned[k] for k in ("prior","mapping","smoothing","task","training_transform","inner_folds")})
        if method in ("frequency","count"):
            item.update({k:learned[k] for k in ("counts","total","min_count")})
        if method in ("knn","iterative"):
            item.update(prepared.fit_assets[i])
        steps.append(item)
    payload={"schema":SCHEMA,"input_columns":m["source_columns"],"output_columns":m["output_columns"],"target":m["target"],
             "source_sha256":m["source_sha256"],"training_rows":m["counts"]["train"],"excluded_columns":[m["source_columns"][i] for i in m.get("excluded_features", [])],"steps":steps,
             "training_provenance":{"identifier_column":m.get("identifier_column"),"seed":m["seed"],"split_mode":m["split_mode"],"requested_percent":m["requested_percent"],"group_column":m["group_column"],"timestamp_column":m.get("timestamp_column"),"deduplicate":m["deduplicate"],"training_ids_sha256":digest([i for i,_ in prepared.partitions["train"]])}}
    validate(payload)
    return {"payload":payload,"sha256":digest(payload)}


def validate(p):
    if not isinstance(p,dict) or p.get("schema")!=SCHEMA:raise ValueError("Unsupported fitted pipeline")
    cols=_strings(p.get("input_columns"), 1024);out=_strings(p.get("output_columns"));target=p.get("target")
    if target not in cols or len(cols)<2 or not isinstance(p.get("steps"),list) or len(p["steps"])>40:raise ValueError("Invalid fitted pipeline shape")
    if type(p.get("training_rows")) is not int or p["training_rows"]<1:raise ValueError("Invalid training row count")
    if not isinstance(p.get("source_sha256"),str) or len(p["source_sha256"])!=64 or any(c not in "0123456789abcdef" for c in p["source_sha256"]):raise ValueError("Invalid source SHA-256")
    excluded=_strings(p.get("excluded_columns", []), 1024)
    if any(c not in cols or c==target for c in excluded):raise ValueError("Invalid excluded columns")
    current=[c for c in cols if c not in excluded];terminal=set(excluded)
    for s in p["steps"]:
        if not isinstance(s,dict) or s.get("method") not in METHODS or s.get("column") not in cols or s["column"]==target or s["column"] in terminal:raise ValueError("Invalid fitted step")
        name=s["column"];method=s["method"];pos=current.index(name)
        if method in ("mean","median"): _finite(s.get("fill"))
        elif method in ("mode","constant"):
            if not isinstance(s.get("fill"),str) or not s["fill"].strip() or len(s["fill"])>256:raise ValueError("Invalid mode")
        elif method in ("advanced_standard","advanced_minmax","maxabs"):
            _finite(s.get("center")); offset=_finite(s.get("offset"))
            if _finite(s.get("scale"))<=0 or type(s.get("n_finite")) is not int or not 2<=s["n_finite"]<=p["training_rows"]:raise ValueError("Invalid affine parameters")
            bounds=s.get("feature_range")
            if method=="advanced_minmax":
                if not isinstance(bounds,list) or len(bounds)!=2 or _finite(bounds[0])!=offset or _finite(bounds[1])<=offset:raise ValueError("Invalid feature range")
            elif bounds is not None or offset!=0 or (method=="maxabs" and s["center"]!=0):raise ValueError("Invalid affine parameters")
        elif method in ("standard","minmax","robust","robust_mad","robust_iqr"):
            _finite(s.get("center"))
            if _finite(s.get("scale"))<=0:raise ValueError("Invalid scale")
        elif method in ("clip_iqr","clip_z","winsorize","clip_mad","clip_zscore"):
            if _finite(s.get("lower"))>_finite(s.get("upper")):raise ValueError("Invalid clip bounds")
        elif method in ("quantile_uniform","quantile_gaussian"):
            k=s.get("knots"); q=s.get("probabilities"); n=s.get("n_finite")
            if type(n) is not int or not 3<=n<=p["training_rows"] or not isinstance(k,list) or not isinstance(q,list) or not 2<=len(k)==len(q)<=min(n,100000):raise ValueError("Invalid quantile shape")
            k=list(map(_finite,k));q=list(map(_finite,q))
            if not 0<q[0]<q[-1]<1 or any(a>=b for a,b in zip(k,k[1:])) or any(a>=b for a,b in zip(q,q[1:])):raise ValueError("Invalid quantile order")
        elif method in ("advanced_boxcox","advanced_yeojohnson"):
            _finite(s.get("lambda_value"))
            if type(s.get("optimized")) is not bool or type(s.get("n_finite")) is not int or not 3<=s["n_finite"]<=p["training_rows"]:raise ValueError("Invalid power provenance")
        elif method in ("boxcox","yeojohnson"):
            if not -2<=_finite(s.get("lambda_value"))<=2:raise ValueError("Invalid power lambda")
        elif method=="target_encoding":
            prior=_finite(s.get("prior")); smoothing=_finite(s.get("smoothing")); mapping=s.get("mapping")
            if smoothing<0 or s.get("task") not in ("regression","binary") or s.get("training_transform")!="out_of_fold" or type(s.get("inner_folds")) is not int or not 2<=s["inner_folds"]<=5 or not isinstance(mapping,list) or not 1<=len(mapping)<=4096:raise ValueError("Invalid target encoding parameters")
            keys=set()
            for pair in mapping:
                if not isinstance(pair,list) or len(pair)!=2:raise ValueError("Invalid target mapping")
                k,v=pair
                if (k is not None and (not isinstance(k,str) or not k.strip() or len(k)>256)) or k in keys:raise ValueError("Invalid target category")
                keys.add(k);_finite(v)
                if s["task"]=="binary" and not 0<=v<=1:raise ValueError("Invalid binary encoding")
            if s["task"]=="binary" and not 0<=prior<=1:raise ValueError("Invalid binary prior")
            terminal.add(name)
        elif method in ("frequency","count"):
            counts=s.get("counts"); total=s.get("total"); minimum=s.get("min_count")
            if type(total) is not int or total!=p["training_rows"] or type(minimum) is not int or minimum<1 or not isinstance(counts,list) or not 1<=len(counts)<=4096:raise ValueError("Invalid frequency parameters")
            keys=set(); count=0
            for pair in counts:
                if not isinstance(pair,list) or len(pair)!=2:raise ValueError("Invalid frequency pair")
                k,n=pair
                if (k is not None and (not isinstance(k,str) or not k.strip() or len(k)>256)) or k in keys or type(n) is not int or n<1:raise ValueError("Invalid frequency category")
                keys.add(k);count+=n
            if count!=total:raise ValueError("Invalid frequency total")
            terminal.add(name)
        elif method in ("onehot","ordinal"):
            cats=_strings(s.get("categories"),32)
            if not cats or any(len(c)>256 for c in cats):raise ValueError("Invalid categories")
            terminal.add(name)
            if method=="onehot":
                names=_strings(s.get("output_columns"),34)
                expected=[f"{name}__cat_{i+1}" for i in range(len(cats))]+[f"{name}__missing",f"{name}__unknown"]
                if names!=expected or set(names)&(set(current)-{name}):raise ValueError("Invalid one-hot schema")
                current[pos:pos+1]=names
        elif method=="missing_indicator":
            expected=name+"__missing_indicator"
            if s.get("output_columns")!=[expected] or expected in cols or expected in current:raise ValueError("Invalid missing indicator schema")
            current.append(expected)
        elif method=="drop":
            terminal.add(name);current.pop(pos)
        elif method=="iterative":
            pred=_strings(s.get("predictors"),31)
            protected={target,name,p.get("training_provenance",{}).get("group_column"),p.get("training_provenance",{}).get("timestamp_column")}
            if not pred or any(x not in cols or x not in current or x in terminal or x in protected for x in pred) or name in protected-{name}:
                raise ValueError("Invalid iterative predictors")
            if name in (p.get("training_provenance",{}).get("group_column"),p.get("training_provenance",{}).get("timestamp_column")):
                raise ValueError("Protected iterative column")
            try:
                transform_iterative([[0.0]*(len(pred)+1)],s["model"])
            except (KeyError,TypeError,ValueError,OverflowError) as exc:
                raise ValueError("Invalid fitted iterative model") from exc
        elif method=="knn":
            pred=_strings(s.get("predictors"),4)
            if not pred or any(x not in cols or x not in current or x in terminal or x in (target,name) for x in pred):raise ValueError("Invalid KNN predictors")
            k=s.get("k")
            if type(k) is not int or not 1<=k<=15:raise ValueError("Invalid KNN k")
            scales=s.get("scales")
            if not isinstance(scales,list) or len(scales)!=len(pred) or any(_finite(v)<=0 for v in scales):raise ValueError("Invalid KNN scale")
            donors=s.get("donors")
            if not isinstance(donors,list) or not 1<=len(donors)<=50000 or len(donors)>p["training_rows"]:raise ValueError("Invalid KNN donors")
            for row in donors:
                if not isinstance(row,list) or len(row)!=len(pred)+1:raise ValueError("Invalid KNN donor width")
                for v in row:_finite(v)
            _finite(s.get("fallback"))
        if len(current)>256:raise ValueError("Output column budget exceeded")
    if current!=out or len(out)<2:raise ValueError("Fitted output schema mismatch")
    return p


def verified(envelope):
    if not isinstance(envelope,dict) or set(envelope)!={"payload","sha256"}:raise ValueError("Invalid fitted envelope")
    if digest(envelope["payload"])!=envelope["sha256"]:raise ValueError("Fitted pipeline checksum mismatch")
    return validate(envelope["payload"])


def save_fitted(prepared,path:Path):
    if path.suffix.lower()!=".json":raise ValueError("JSON extension required")
    data=canonical(from_prepared(prepared))
    if len(data)>MAX_BYTES:raise ValueError("Fitted artifact exceeds 16 MiB")
    with path.open("xb") as f:f.write(data)


def load_fitted(path:Path):
    with path.open("rb") as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("Fitted artifact exceeds 16 MiB")
    envelope=json.loads(data.decode("utf-8"))
    verified(envelope)
    return envelope


def transform(envelope, columns, records):
    p=verified(envelope);original=p["input_columns"];target=p["target"];ti=original.index(target)
    columns=list(columns);with_target=columns==original
    if not with_target and columns!=[c for c in original if c!=target]:raise ValueError("Exact input schema required (target may be omitted)")
    if not records or len(records)*len(original)>MAX_CELLS:raise ValueError("Empty input or cell budget exceeded")
    rows=[]
    for row in records:
        if len(row)!=len(columns) or any(not isinstance(v,str) for v in row):raise ValueError("Invalid input row")
        r=list(row)
        if not with_target:r.insert(ti,"")
        rows.append(r)
    current=original.copy()
    for name in p.get("excluded_columns", []):
        pos=current.index(name);current.pop(pos)
        for row in rows:row.pop(pos)
    for s in p["steps"]:
        pos=current.index(s["column"]);method=s["method"]
        if method=="missing_indicator":
            if len(rows)*(len(current)+1)>MAX_CELLS:raise ValueError("Output cell budget exceeded")
            for row in rows:row.append(str(int(not row[pos].strip())))
            current.extend(s["output_columns"]);continue
        if method=="drop":
            for row in rows:row.pop(pos)
            current.pop(pos);continue
        if method=="iterative":
            apply_iterative(rows,[pos]+[current.index(c) for c in s["predictors"]],s["model"],fmt);continue
        if method=="knn":
            apply_knn({"new":list(enumerate(rows,1))},pos,[current.index(c) for c in s["predictors"]],s,fmt);continue
        if "category_guard" in s:
            g=s["category_guard"]
            CategoryGuard(tuple(g["columns"]),tuple(tuple(tuple(pair) for pair in c) for c in g["counts"]),g["min_count"],g["policy"]).audit({"feature":row[pos]} for row in rows)
        if method=="target_encoding":
            encoder=TargetEncoder(s["prior"],tuple(tuple(pair) for pair in s["mapping"]),s["smoothing"],s["task"])
            for row,value in zip(rows,encoder.transform(row[pos] for row in rows)):row[pos]=fmt(value)
            continue
        if method in ("frequency","count"):
            encoder=FrequencyEncoder(method,tuple(tuple(pair) for pair in s["counts"]),s["total"],s["min_count"])
            for row,(value,status) in zip(rows,encoder.transform(row[pos] for row in rows)):row[pos]=fmt(value)
            continue
        if method in ("onehot","ordinal"):
            cats=s["categories"];lookup={v:i for i,v in enumerate(cats)}
            if method=="onehot":
                width=len(cats)+2
                if len(rows)*(len(current)+width-1)>MAX_CELLS:raise ValueError("Output cell budget exceeded")
                for row in rows:
                    v=row[pos];one=["0"]*width;one[lookup.get(v,len(cats)+1) if v.strip() else len(cats)]="1";row[pos:pos+1]=one
                current[pos:pos+1]=s["output_columns"];continue
            for row in rows:row[pos]=str(lookup.get(row[pos],-1) if row[pos].strip() else -2)
            continue
        for row in rows:
            v=row[pos];x=number(v)
            if method in ("mode","constant"):v=s["fill"] if not v.strip() else v
            elif method in ("mean","median"):v=fmt(s["fill"]) if x is None else v
            elif x is None:v=""
            elif method in ("advanced_standard","advanced_minmax","maxabs"):v=fmt((x-s["center"])/s["scale"]+s["offset"])
            elif method in ("standard","minmax","robust","robust_mad","robust_iqr"):v=fmt((x-s["center"])/s["scale"])
            elif method in ("clip_iqr","clip_z","winsorize","clip_mad","clip_zscore"):v=fmt(min(s["upper"],max(s["lower"],x)))
            elif method in ("quantile_uniform","quantile_gaussian"):v=fmt(QuantileTransform(method.removeprefix("quantile_"),s["knots"],s["probabilities"],s["n_finite"]).transform([x])[0])
            elif method in ("advanced_boxcox","advanced_yeojohnson"):v=fmt(PowerTransform(method.removeprefix("advanced_"),s["lambda_value"],s["n_finite"],s["optimized"]).transform([x])[0])
            elif method in ("boxcox","yeojohnson"):v=fmt(power(x,s["lambda_value"],method))
            elif method=="log1p":
                if x<=-1:raise ValueError("log1p requires x > -1")
                v=fmt(math.log1p(x))
            row[pos]=v
    if not with_target:
        i=current.index(target);current.pop(i)
        for row in rows:row.pop(i)
    return current,rows
