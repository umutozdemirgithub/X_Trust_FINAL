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
