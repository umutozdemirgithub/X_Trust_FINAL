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
                fields=["record","fold","actual","predicted","probability","decision_score"]
                if any("probabilities" in row for row in result["predictions"]):
                    fields.append("probabilities")
                writer=csv.DictWriter(buf,fieldnames=fields)
                writer.writeheader()
                for row in result["predictions"]:
                    row=dict(row)
                    if "probabilities" in row:
                        row["probabilities"]=json.dumps(row["probabilities"],allow_nan=False)
                    writer.writerow(row)
                z.writestr("predictions.csv",buf.getvalue().encode("utf-8-sig"))
        except Exception:
            stream.close();path.unlink(missing_ok=True);raise


def run_mice_experiment(protocol_registry, pipeline_registry, role_registry,
                        prepared, source_path, *, estimator='OLS', m=5,
                        sweeps=10, seed=42):
    """Explicit experimental training gateway; never accepts caller matrices.

    Only supported affine scaling steps are accepted by evaluate_bound.
    """
    if estimator != 'OLS':
        raise ValueError('Experimental MICE supports only OLS')
    from xtrust.application.mice_workflow import evaluate_bound
    result = evaluate_bound(protocol_registry, pipeline_registry, role_registry,
                            prepared, source_path, m=m, sweeps=sweeps, seed=seed)
    return result


def run_feature_experiment(records, prepared, roles, registry, protocol, steps,
                           task, *, feature_approval, model_name, parameters=None):
    """Explicit approved feature-CV route; never falls back to ordinary training."""
    from xtrust.application.feature_training import run_feature_training
    return run_feature_training(records, prepared, roles, registry, protocol,
                                steps, task, feature_approval=feature_approval,
                                model_name=model_name, parameters=parameters)


def run_selected_experiment(records, prepared, roles, registry, protocol, task, name, mode, k, seed, gap, parameters, feature_steps_json=None, feature_approval=None):
    """Single-model dispatcher; an explicit feature draft never falls back."""
    from xtrust.domain.locked_protocol import training_plan
    registry.require(prepared, roles)
    training_plan(protocol, prepared, mode, k, seed, gap)
    if feature_steps_json is None:
        if feature_approval is not None:
            raise ValueError("Unexpected feature approval")
        return run_experiment(records, prepared, task, name, mode, k, seed, gap, parameters, protocol)
    if mode not in ("kfold", "stratified", "group", "stratified_group", "walk", "sliding"):
        raise ValueError("Feature training requires supported cross-validation")
    from xtrust.science.imbalance import split_parameters
    if split_parameters(parameters)[1]["method"] != "none":
        raise ValueError("Imbalance processing with approved feature engineering is not yet supported")
    parameters, _ = split_parameters(parameters)
    steps = json.loads(feature_steps_json)
    if not isinstance(steps, list) or not steps:
        raise ValueError("Nonempty feature draft required")
    return run_feature_experiment(records, prepared, roles, registry, protocol, steps, task,
                                  feature_approval=feature_approval, model_name=name, parameters=parameters)
