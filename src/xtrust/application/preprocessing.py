"""Prepare preview and export a reproducible, non-destructive split bundle."""
import csv
import io
import json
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
    if group==target or train+val>=100 or mode not in ("random","ordered","stratified") or type(plan.get("dedup")) is not bool:
        raise ValueError("Invalid split configuration")
    steps=[]
    for step in plan["steps"]:
        if not isinstance(step,dict) or type(step.get("column")) is not int or step["column"] not in range(n) or step["column"]==target or step.get("method") not in METHODS:
            raise ValueError("Invalid draft transformation")
        clean={"column":step["column"],"method":step["method"]}
        if clean["method"]=="knn":
            predictor,k=step.get("predictor"),step.get("k")
            if type(predictor) is not int or predictor not in range(n) or predictor in (target,group,clean["column"]) or type(k) is not int or not 1<=k<=15:
                raise ValueError("Invalid KNN draft")
            clean.update(predictor=predictor,k=k)
        steps.append(clean)
    return {"schema":"xtrust-pipeline-draft-v1","columns":list(columns),"target":target,"group":group,"mode":mode,"train":train,"validation":val,"seed":seed,"dedup":plan["dedup"],"steps":steps}


def save_plan(plan,columns,path:Path):
    clean=validate_plan(plan,columns)
    if path.suffix.lower()!=".json":raise ValueError("JSON extension required")
    with path.open("x",encoding="utf-8") as f:json.dump(clean,f,ensure_ascii=False,indent=2,allow_nan=False)


def load_plan(columns,path:Path):
    if path.stat().st_size>131072:raise ValueError("Draft exceeds 128 KiB")
    return validate_plan(json.loads(path.read_text(encoding="utf-8")),columns)
