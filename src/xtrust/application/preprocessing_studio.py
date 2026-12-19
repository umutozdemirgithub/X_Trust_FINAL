"""G11 read-only, provenance-aligned studio diagnostics and explicit export."""
import csv
from pathlib import Path
from xtrust.science.statistics import number
from xtrust.science.encoding_advisor import comparison_histogram

FILTERS=("all","changed","missing","unchanged")
CATEGORICAL={"onehot","ordinal","frequency","count","target_encoding"}

def _missing(v):
    return not str(v).strip() or str(v).strip().casefold().lstrip("+-") in ("nan","inf","infinity")

def _selection(prepared,source,output):
    if type(source) is not int or not 0<=source<len(prepared.manifest["source_columns"]):
        raise ValueError("Invalid source feature")
    info=prepared.manifest["source_output_lineage"][source]
    if info["source_index"]!=source or info["role"] not in ("predictor","excluded","timestamp"):
        raise ValueError("Choose a predictor, excluded feature or timestamp")
    options=info["primary_outputs"]+info["derived_outputs"]
    if not isinstance(output,str) or (options and output not in options) or (not options and output!=""):
        raise ValueError("Output does not belong to source lineage")
    return info,prepared.columns.index(output) if output else None

def _pairs(records,prepared,source,output):
    info,pos=_selection(prepared,source,output)
    seen=set()
    for i,row in prepared.partitions["train"]:
        if type(i) is not int or not 1<=i<=len(records) or i in seen or len(row)!=len(prepared.columns):
            raise ValueError("Invalid training record membership")
        seen.add(i)
        if len(records[i-1])!=len(prepared.manifest["source_columns"]):raise ValueError("Invalid source row width")
        a=records[i-1][source];b=row[pos] if pos is not None else None
        status="removed" if b is None else "derived" if output in info["derived_outputs"] or output!=info["source"] or set(info["methods"])&CATEGORICAL else "unchanged" if a==b else "changed"
        yield (i,a,b,status)

def _matches(row,filter_key):
    _,a,b,status=row
    return filter_key=="all" or filter_key=="changed" and status!="unchanged" or filter_key=="missing" and (_missing(a) or b is not None and _missing(b)) or filter_key=="unchanged" and status=="unchanged"

def comparison(records,prepared,source,output,filter_key="all",page=0,page_size=25):
    if filter_key not in FILTERS or type(page) is not int or page<0 or type(page_size) is not int or not 1<=page_size<=100:
        raise ValueError("Invalid comparison page or filter")
    info,pos=_selection(prepared,source,output)
    rows=list(_pairs(records,prepared,source,output))
    if len(rows)>100000:raise ValueError("Studio training comparison exceeds 100,000 rows")
    filtered=[r for r in rows if _matches(r,filter_key)]
    counts={s:sum(r[3]==s for r in rows) for s in ("changed","unchanged","removed","derived")}
    before_missing=sum(_missing(r[1]) for r in rows)
    after_missing=sum(_missing(r[2]) for r in rows) if pos is not None else None
    scalar=output==info["source"] and not set(info["methods"])&CATEGORICAL
    histogram=None; scatter=[]
    if scalar:
        finite=[(number(a),number(b)) for _,a,b,_ in rows if number(a) is not None and number(b) is not None]
        if finite:
            try:histogram=comparison_histogram([r[1] for r in rows],[r[2] for r in rows])
            except (ValueError,ArithmeticError):pass
            # Deterministic evenly spaced indices; no inference from the plot.
            n=len(finite);step=max(1,(n+499)//500);scatter=[list(p) for p in finite[::step]]
    return dict(scope="outer_train_only",source=info["source"],output=output,role=info["role"],
                methods=info["methods"],scalar_pair=scalar,total=len(rows),filtered=len(filtered),page=page,
                page_size=page_size,counts=counts,before_missing=before_missing,after_missing=after_missing,
                numeric_pairs=len(finite) if scalar else None,histogram=histogram,scatter=scatter,
                rows=[[i,a[:512],b[:512] if b is not None else None,s] for i,a,b,s in filtered[page*page_size:(page+1)*page_size]])

def export_comparison(records,prepared,source,output,path):
    """Full training pairs, untruncated text, source IDs. Never overwrite."""
    path=Path(path)
    if path.suffix.lower()!=".csv":raise ValueError("CSV extension required")
    info,_=_selection(prepared,source,output)
    if len(prepared.partitions["train"])>100000:raise ValueError("Studio training comparison exceeds 100,000 rows")
    count=0
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        try:
            w=csv.writer(f);w.writerow(["source_record","source_column","before","output_column","after","status"])
            for i,a,b,s in _pairs(records,prepared,source,output):
                w.writerow([i,info["source"],a,output,b,s]);count+=1
        except Exception:
            f.close();path.unlink(missing_ok=True);raise
    return count
