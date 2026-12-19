"""Prepare preview and export a reproducible, non-destructive split bundle."""
import csv
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from xtrust.science.preprocessing import Prepared, PARTS, prepare


def preview(result: Prepared, partition: str, page: int=0, size: int=25):
    if partition not in PARTS or page<0 or not 1<=size<=100:
        raise ValueError("Invalid preview request")
    rows=result.partitions[partition]
    return {"columns":result.columns,"total":len(rows),"rows":[[i,*[v[:512] for v in r]] for i,r in rows[page*size:(page+1)*size]]}


def export_bundle(result: Prepared, path: Path):
    if path.suffix.lower()!=".zip":
        raise ValueError("ZIP extension required")
    # Exclusive open ensures neither original input nor existing artifact can be overwritten.
    with path.open("xb") as stream:
        try:
            with ZipFile(stream,"w",ZIP_DEFLATED) as z:
                for key in PARTS:
                    with z.open(key+".csv","w") as raw, io.TextIOWrapper(raw,encoding="utf-8-sig",newline="") as text:
                        w=csv.writer(text);w.writerow(result.columns)
                        w.writerows(row for _,row in result.partitions[key])
                with z.open("row_provenance.csv","w") as raw, io.TextIOWrapper(raw,encoding="utf-8-sig",newline="") as text:
                    w=csv.writer(text);w.writerow(["partition","output_row","source_record"])
                    for key in PARTS:
                        for i,(source,_) in enumerate(result.partitions[key],1):w.writerow([key,i,source])
                z.writestr("pipeline_manifest.json",json.dumps(result.manifest,ensure_ascii=False,indent=2,allow_nan=False))
        except Exception:
            # Only the brand-new file owned by this operation is removed.
            stream.close()
            path.unlink(missing_ok=True)
            raise


def validate_plan(plan, columns):
    """A portable draft only; no fitted parameters or arbitrary code."""
    from xtrust.science.preprocessing import METHODS
    if not isinstance(plan,dict) or plan.get("schema")!="xtrust-pipeline-draft-v1" or plan.get("columns")!=list(columns):
        raise ValueError("Draft schema or exact ordered column names do not match")
    if not isinstance(plan.get("steps"),list) or len(plan["steps"])>40:
        raise ValueError("Invalid step list")
    n=len(columns)
    def integer(name,lo,hi):
        v=plan.get(name)
        if type(v) is not int or not lo<=v<=hi:raise ValueError("Invalid "+name)
        return v
    target=integer("target",0,n-1);group=integer("group",-1,n-1)
    train=integer("train",1,98);val=integer("validation",1,98);seed=integer("seed",0,2147483647)
    mode=plan.get("mode")
    if group==target or train+val>=100 or mode not in ("random","ordered","stratified","chronological") or type(plan.get("dedup")) is not bool:
        raise ValueError("Invalid split configuration")
    timestamp=plan.get("timestamp",-1)
    if type(timestamp) is not int or timestamp not in range(-1,n) or (timestamp>=0 and timestamp in (target,group)) or (mode=="chronological" and timestamp<0):raise ValueError("Invalid timestamp")
    steps=[]
    for step in plan["steps"]:
        if not isinstance(step,dict) or type(step.get("column")) is not int or step["column"] not in range(n) or step["column"]==target or step.get("method") not in METHODS:
            raise ValueError("Invalid draft transformation")
        clean={"column":step["column"],"method":step["method"]}
        from xtrust.science.temporal_preprocessing import TEMPORAL, normalize_temporal
        if clean["method"] in TEMPORAL:
            if mode!="chronological":raise ValueError("Temporal draft requires chronological split")
            clean=normalize_temporal(step)
        if clean["method"]=="knn":
            predictor,k=step.get("predictor"),step.get("k")
            if type(predictor) is not int or predictor not in range(n) or predictor in (target,group,timestamp,clean["column"]) or type(k) is not int or not 1<=k<=15:
                raise ValueError("Invalid KNN draft")
            clean.update(predictor=predictor,k=k)
            if "predictors" in step:
                pp=step["predictors"]
                if not isinstance(pp,list) or not 2<=len(pp)<=4 or any(type(v) is not int or v not in range(n) or v in (target,group,timestamp,clean["column"]) for v in pp) or len(set(pp))!=len(pp) or pp[0]!=predictor:raise ValueError("Invalid multivariate predictors")
                clean["predictors"]=pp
        method=clean["method"]
        def finite(key):
            v=step[key]
            if type(v) not in (int,float) or not math.isfinite(v):raise ValueError("Invalid "+key)
            return v
        def interval(key,unit=False):
            v=step[key]
            if (not isinstance(v,list) or len(v)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v)
                    or not v[0]<v[1] or unit and not 0<=v[0]<v[1]<=1):
                raise ValueError("Invalid "+key)
            return v.copy()
        if method in ("onehot","ordinal","frequency","count","target_encoding") and "unknown_policy" in step:
            if step["unknown_policy"] not in ("fallback","reject"):raise ValueError("Invalid unknown policy")
            clean["unknown_policy"]=step["unknown_policy"]
        if method=="ordinal" and "order" in step:
            order=step["order"]
            if not isinstance(order,list) or not 1<=len(order)<=32 or any(not isinstance(v,str) or not v.strip() or len(v)>256 for v in order) or len(set(order))!=len(order):raise ValueError("Invalid ordinal order")
            clean["order"]=order.copy()
        if method in ("frequency","count") and "min_count" in step:
            if type(step["min_count"]) is not int or step["min_count"]<1:raise ValueError("Invalid min_count")
            clean["min_count"]=step["min_count"]
        if method=="target_encoding":
            if group>=0 or mode not in ("random","stratified"):raise ValueError("Target encoding requires IID split")
            if "smoothing" in step:
                if finite("smoothing")<0:raise ValueError("Invalid smoothing")
                clean["smoothing"]=step["smoothing"]
            if "task" in step:
                if step["task"] not in ("regression","binary"):raise ValueError("Invalid target encoding task")
                clean["task"]=step["task"]
        if method=="constant":
            value=step.get("value")
            if not isinstance(value,str) or not value.strip() or len(value)>256:raise ValueError("Invalid constant value")
            clean["value"]=value
        if method=="iterative":
            pp=step.get("predictors")
            if not isinstance(pp,list) or not 1<=len(pp)<=31 or any(type(v) is not int or v not in range(n) or v in (target,group,timestamp,clean["column"]) for v in pp) or len(set(pp))!=len(pp):raise ValueError("Invalid iterative predictors")
            clean["predictors"]=pp.copy()
        if method=="advanced_minmax" and "feature_range" in step:clean["feature_range"]=interval("feature_range")
        if method in ("advanced_boxcox","advanced_yeojohnson") and "lambda_value" in step:clean["lambda_value"]=finite("lambda_value")
        if method=="robust_iqr" and "quantile_range" in step:clean["quantile_range"]=interval("quantile_range",True)
        if method in ("clip_mad","clip_zscore") and "threshold" in step:
            if finite("threshold")<=0:raise ValueError("Invalid threshold")
            clean["threshold"]=step["threshold"]
        if method=="winsorize":
            for key in ("lower_quantile","upper_quantile"):
                if key in step:clean[key]=finite(key)
            if not 0<=clean.get("lower_quantile",.01)<clean.get("upper_quantile",.99)<=1:raise ValueError("Invalid winsorize quantiles")
        steps.append(clean)
    result={"schema":"xtrust-pipeline-draft-v1","columns":list(columns),"target":target,"group":group,"mode":mode,"train":train,"validation":val,"seed":seed,"dedup":plan["dedup"],"steps":steps}
    workflow_mode=plan.get("workflow_mode","expert")
    if workflow_mode not in ("automatic","smart_guided","expert"):raise ValueError("Invalid preprocessing workflow mode")
    if "workflow_mode" in plan:result["workflow_mode"]=workflow_mode
    excluded=plan.get("excluded_features", [])
    if not isinstance(excluded,list) or any(type(j) is not int or j not in range(n) or j in (target,group,timestamp if mode=="chronological" else -1) for j in excluded) or len(set(excluded))!=len(excluded):raise ValueError("Invalid excluded features")
    identifier=plan.get("identifier_column",-1)
    if type(identifier) is not int or not -1<=identifier<n or (identifier>=0 and identifier not in excluded):raise ValueError("Invalid identifier column")
    if identifier>=0:result["identifier_column"]=identifier
    if excluded:result["excluded_features"]=excluded
    terminal=set(excluded)
    for item in steps:
        j=item["column"];method=item["method"]
        if j in terminal or j==group and method!="drop" or j==timestamp and method not in ("drop","ts_cyclic"):
            raise ValueError("Draft transformation conflicts with protected/terminal role")
        if any(v in terminal for v in item.get("predictors",[item["predictor"]] if "predictor" in item else [])):
            raise ValueError("Draft predictor has been removed or encoded")
        if method=="ts_cyclic" and j!=timestamp:raise ValueError("Calendar encoding requires timestamp")
        if method in ("drop","onehot","ordinal","frequency","count","target_encoding"):terminal.add(j)
    if timestamp>=0:
        if timestamp==identifier:raise ValueError("Timestamp and identifier must be distinct")
        if mode!="chronological" and timestamp not in excluded and not any(s["column"]==timestamp and s["method"]=="drop" for s in steps):raise ValueError("Timestamp must not become a predictor")
        result["timestamp"]=timestamp
    return result


def save_plan(plan,columns,path:Path):
    clean=validate_plan(plan,columns)
    if path.suffix.lower()!=".json":raise ValueError("JSON extension required")
    with path.open("x",encoding="utf-8") as f:json.dump(clean,f,ensure_ascii=False,indent=2,allow_nan=False)


def load_plan(columns,path:Path):
    if path.stat().st_size>131072:raise ValueError("Draft exceeds 128 KiB")
    return validate_plan(json.loads(path.read_text(encoding="utf-8")),columns)


def transform_to_csv(fitted_path, columns, records, destination):
    from xtrust.science.fitted_pipeline import load_fitted, transform
    import hashlib
    destination=Path(destination)
    if destination.suffix.lower()!=".csv":raise ValueError("CSV extension required")
    fitted=load_fitted(Path(fitted_path))
    out,rows=transform(fitted,columns,records)
    with destination.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f);writer.writerow(out);writer.writerows(rows)
    return {"kind":"transform","rows":len(rows),"columns":out,"fitted_sha256":fitted["sha256"],"output_sha256":hashlib.sha256(destination.read_bytes()).hexdigest(),"refit":False}


def export_validation(plan,path):
    path=Path(path)
    if path.suffix.lower()!=".json":raise ValueError("JSON extension required")
    with path.open("x",encoding="utf-8") as f:json.dump(plan,f,ensure_ascii=False,indent=2,allow_nan=False)


# Application boundary: the UI never imports scientific internals.
from xtrust.science.fitted_pipeline import save_fitted
from xtrust.science.validation import plan_validation as _plan_validation
from xtrust.application.locked_protocol import LockedProtocol


def plan_validation(records, prepared, mode, k, seed, timestamp=-1, gap=0, **options):
    plan = _plan_validation(records, prepared, mode, k, seed, timestamp, gap, **options)
    locked = LockedProtocol.from_prepared(prepared)
    plan["split_id"] = locked.split_id
    plan["validation_id"] = locked.with_validation(plan).validation_id
    return plan


def temporal_resample_preview(records, prepared, feature, interval, reducer):
    """Feature-only raw outer-train bins; no implicit change to approved data."""
    from xtrust.science.temporal_preprocessing import causal_resample
    m=prepared.manifest
    if m["split_mode"]!="chronological":raise ValueError("Verified chronological split required")
    cols=m["source_columns"]
    if type(feature) is not int or not 0<=feature<len(cols):raise ValueError("Invalid feature")
    if feature in m["excluded_features"] or cols[feature] in (m["target"],m["group_column"],m["timestamp_column"],m["identifier_column"]) or any(s["column"]==feature and s["method"]=="drop" for s in m["pipeline_spec"]):
        raise ValueError("Choose a retained predictor, not a protected role")
    ids=[i for i,_ in prepared.partitions["train"]]
    result=causal_resample([records[i-1] for i in ids],cols.index(m["timestamp_column"]),[feature],
                           interval_seconds=interval,group=cols.index(m["group_column"]) if m["group_column"] else -1,reducer=reducer)
    for row in result["rows"]:row["source_ids"]=[ids[i-1] for i in row["source_ids"]]
    result.update(scope="outer_train_raw_only",feature=cols[feature],source_sha256=m["source_sha256"],total=len(result["rows"]))
    return result


def export_temporal_sorted(records, columns, timestamp, group, path):
    from xtrust.science.temporal_preprocessing import sorted_records
    ordered=sorted_records(records,timestamp,group)
    if path.suffix.lower()!=".csv":raise ValueError("CSV extension required")
    with path.open("x",encoding="utf-8-sig",newline="") as stream:
        try:
            writer=csv.writer(stream);writer.writerow(columns)
            writer.writerows(row for _,row in ordered)
        except Exception:
            stream.close();path.unlink(missing_ok=True);raise
    return len(ordered)


# G10 application boundary. The UI does not import science internals.
from xtrust.science.preprocessing_modes import MODES as PREPROCESSING_MODES, mode_report, stage_mode_draft, digest as mode_digest
