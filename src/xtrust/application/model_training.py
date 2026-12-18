"""Experiment presentation and exclusive, non-destructive artifact export."""
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xtrust.science.model_training import run_experiment
from xtrust.science.model_catalog import models as model_specs


def overview(result):
    if not result:return {}
    light={k:v for k,v in result.items() if k not in ("predictions","folds")}
    light["folds"]=[{k:v for k,v in f.items() if k not in ("train_ids","evaluation_ids")} for f in result["folds"]]
    light["prediction_count"]=len(result["predictions"])
    light["prediction_preview"]=result["predictions"][:50]
    return light


def report_text(result):
    if not result:return ""
    data={k:v for k,v in result.items() if k not in ("predictions","charts")}
    return json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)


def export_experiment(result,path:Path):
    if path.suffix.lower()!=".zip":raise ValueError("ZIP extension required")
    with path.open("xb") as stream:
        try:
            with ZipFile(stream,"w",ZIP_DEFLATED) as z:
                z.writestr("experiment_manifest.json",report_text(result))
                z.writestr("scientific_charts.json",json.dumps(result["charts"],ensure_ascii=False,allow_nan=False))
                buf=io.StringIO(newline="")
                writer=csv.DictWriter(buf,fieldnames=["record","fold","actual","predicted","probability","decision_score"])
                writer.writeheader();writer.writerows(result["predictions"])
                z.writestr("predictions.csv",buf.getvalue().encode("utf-8-sig"))
        except Exception:
            stream.close();path.unlink(missing_ok=True);raise
