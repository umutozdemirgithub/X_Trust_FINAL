"""HF06-I: model discovery and train-only, no-fit candidate preflight.

This is a readiness check, not training permission or a guarantee of successful
fit. Existing engines still validate membership, fold-local processing and data
compatibility. Never examine outer-validation/test targets or scores here.
"""
from collections import Counter
import json
from copy import deepcopy

from xtrust.application.comparison import METRICS
from xtrust.application.feature_training import approve_feature_steps
from xtrust.domain.locked_protocol import training_plan
from xtrust.science.advanced_preprocessing import ORDERED
from xtrust.science.temporal_preprocessing import TEMPORAL
from xtrust.science.imbalance import split_parameters, validate_context, categorical_indices, SYNTHETIC
from xtrust.science.model_catalog import configuration, BOOSTING
from xtrust.science.model_training import MODES, _matrix


GROUPS = {
    "linear": "linear", "ridge": "linear", "lasso": "linear", "elasticnet": "linear",
    "logistic": "linear", "huber": "linear", "quantile": "linear",
    "svm": "kernel", "svr": "kernel", "knn": "neighbors", "gnb": "probabilistic",
    "tree": "tree", "tree_reg": "tree", "rf": "ensemble", "extra": "ensemble",
    "ada": "ensemble", "gboost": "ensemble", "hist": "ensemble",
    "xgb": "boosting", "lgbm": "boosting", "cat": "boosting",
    "mlp": "neural", "dnn": "neural", "cnn": "sequence",
}

def catalog_metadata(key, task):
    if key not in GROUPS:
        raise ValueError("Unclassified model")
    return dict(category=GROUPS[key], task=task,
                comparison_supported=key!="cnn",
                sequence_required=key=="cnn",
                multiclass_supported=task=="classification" and key!="svm",
                probability_supported=task=="classification" and key not in ("svm","cnn"),
                nested_supported=(task,key) in (("regression","ridge"),("classification","logistic")))


def locked_selection_protocol(protocol):
    """Tiny public selection summary, never exposes split membership."""
    plan=json.loads(protocol.validation_json)["plan"]
    return dict(mode=plan["mode"],k=plan.get("k",len(plan["folds"])),seed=plan["seed"],
                gap=plan["gap"],split_id=protocol.split_id,validation_id=protocol.validation_id,
                folds=len(plan["folds"]))


def _check_protocol(prepared, protocol, task, mode,k,seed,gap):
    if task not in METRICS or mode not in MODES or type(k) is not int or not 2<=k<=10 or type(seed) is not int or not 0<=seed<=2147483647 or type(gap) is not int or not 0<=gap<=1000:
        raise ValueError("Invalid task, validation settings or seed")
    plan=training_plan(protocol,prepared,mode,k,seed,gap)
    m=prepared.manifest
    if mode in ("stratified","stratified_group") and task!="classification":
        raise ValueError("Stratified folds require classification")
    if m["split_mode"] in ("ordered","chronological") and mode not in ("holdout","test","walk","sliding"):
        raise ValueError("Ordered data requires chronological validation")
    if any(s["method"] in ORDERED for s in m["pipeline_spec"]):
        raise ValueError("Ordered fill is not supported by this model engine")
    if any(s["kind"]=="exact_target_copy" for s in m["leakage_flags"]):
        raise ValueError("Exact target-copy feature detected; drop and refit")
    if m["source_rows"]>30000 or m["source_rows"]*len(m["source_columns"])>500000:
        raise ValueError("Model stage raw data budget exceeded")
    return plan


def preflight(prepared, protocol, task, models, mode,k,seed,gap, *, comparison=False,
              metrics=(), roles=None, pipeline_registry=None, feature_draft=None, feature_approval=None):
    """Return per-candidate checked normalized parameters and warnings.

    All failures prevent registration as READY. Only the outer training matrix,
    and the training membership IDs of approved folds, are read. Any risk
    requiring newly fitted fold features or evaluation labels stays runtime-only.
    """
    plan=_check_protocol(prepared,protocol,task,mode,k,seed,gap)
    if not isinstance(models,list) or not 1<=len(models)<=32 or any(not isinstance(v,dict) or set(v)-{"name","params"} or not isinstance(v.get("name"),str) for v in models):
        raise ValueError("Select 1–32 valid model requests")
    names=[v["name"] for v in models]
    if len(names)!=len(set(names)) or not comparison and len(names)!=1:
        raise ValueError("Select unique model candidates")
    if comparison:
        if mode in ("test","nested"):
            raise ValueError("Independent test and nested search are not comparison selection protocols")
        if not metrics or len(set(metrics))!=len(metrics) or not set(metrics)<=set(METRICS[task]):
            raise ValueError("Select unique supported comparison metrics")
    if feature_draft is not None:
        if mode not in ("kfold","stratified","group","stratified_group","walk","sliding") or roles is None or pipeline_registry is None:
            raise ValueError("Feature engineering requires approved supported CV")
        steps=json.loads(feature_draft)
        if not isinstance(steps,list) or not steps or feature_approval!=approve_feature_steps(prepared,roles,pipeline_registry,protocol,steps):
            raise ValueError("Current feature approval required")
    elif feature_approval is not None:
        raise ValueError("Unexpected feature approval")

    ids,x,y,features=_matrix(prepared,"train",task)
    train_ids=[f["train_ids"] for f in plan["folds"]] if plan else [ids]
    if not train_ids or any(not t for t in train_ids):
        raise ValueError("Empty training membership")
    sizes=[len(t) for t in train_ids]
    counts=[]
    if task=="classification":
        by_id=dict(zip(ids,map(str,y)))
        labels=set(by_id.values())
        if not 2<=len(labels)<=20 or any(not l.strip() for l in labels):
            raise ValueError("Classification requires 2–20 nonempty training classes")
        counts=[Counter(by_id[i] for i in t) for t in train_ids]
        if any(set(c)!=labels for c in counts):
            raise ValueError("Approved training fold lacks a class")
    result=[]
    m=prepared.manifest
    for item in models:
        name=item["name"]
        raw,imbalance=split_parameters(item.get("params",{}))
        params=configuration(task,name,raw)
        validate_context(imbalance,task,name,mode,m,params)
        method=imbalance["method"]
        if feature_draft is not None and (name=="dnn" or method!="none"):
            raise ValueError("DNN or imbalance processing with feature-engineering gateway is not supported")
        if mode=="nested" and (task,name) not in (("regression","ridge"),("classification","logistic")):
            raise ValueError("Nested CV supports Ridge and Logistic Regression only")
        if task=="classification" and len(counts[0])>2 and name=="svm":
            raise ValueError("Multiclass SVM score evaluation is not supported")
        if method in SYNTHETIC:
            categorical_indices(features,m,x,method)
            k_neighbors=imbalance["k_neighbors"]
            if any(sum(c.values())<=k_neighbors or any(n<=k_neighbors for n in c.values() if n<max(c.values())) for c in counts):
                raise ValueError("Minority class requires more training rows than k_neighbors in every fold")
        if name=="knn" and method in ("none","class_weight","random_under"):
            limit=min(sizes) if method!="random_under" else min(min(c.values())*len(c) for c in counts)
            if params["n_neighbors"]>limit:
                raise ValueError("KNN k exceeds smallest fitting fold")
        if name in ("svm","svr") and method in ("none","class_weight") and (max(sizes)>8000 or max(sizes)**2>40_000_000):
            raise ValueError("Kernel SVM training work budget exceeded")
        if name=="dnn":
            if any(s["method"] in TEMPORAL for s in m["pipeline_spec"]) and params["validation_fraction"]>0:
                raise ValueError("Temporal preprocessing with DNN internal validation is not approved")
            if (params["patience"] or params["scheduler"]!="off") and not params["validation_fraction"]:
                raise ValueError("DNN early stopping or scheduler requires internal validation")
            if params["device"]=="cuda":
                import torch
                if not torch.cuda.is_available():raise ValueError("CUDA is not available in this runtime")
        notes=[]
        if name=="svm":
            notes.append("SVM_NO_PROBABILITY")
        if method in SYNTHETIC:
            notes.append("FOLD_LOCAL_CATEGORY_CHECK")
        if feature_draft is not None or name in ("dnn","mlp") or name in BOOSTING:
            notes.append("RUNTIME_RESOURCE_CHECK")
        result.append(dict(model=name,parameters=params,imbalance=imbalance,notes=notes))
    return dict(scope="outer_train_only",training_folds=len(sizes),minimum_training_rows=min(sizes),
                predictors=len(features),classes=len(counts[0]) if counts else None,models=result,
                runtime_checks_required=True)


class ManualSelection:
    """Link explicit READY selection receipts to later exact training requests.

    The workflow revision is part of the handoff. An edited/reverted selection
    cannot silently execute an old READY record, even if its recipe hash matches.
    """
    def __init__(self):
        self._pending={}

    def _matches(self, existing, run, workflow):
        return (existing["revision"]==workflow.entries[run["channel"]].revision
                and workflow.entries[run["channel"]].running is None
                and all(existing["run"][k]==run[k] for k in
                    ("channel","source_sha256","configuration_sha256","upstream_run_id")))

    def stage(self, run, check, registry, workflow):
        if run["channel"] not in ("model","comparison") or run.get("origin","MANUAL")!="MANUAL" or run["configuration"]["mode"] in ("test","nested"):
            raise ValueError("Only manual validation candidates can be staged")
        old=self._pending.get(run["channel"])
        if old and self._matches(old,run,workflow):
            return old["run"]
        # Complete and verify the new registry registration before superseding
        # the previous READY group. No partial READY batch.
        run["candidate_ids"]=registry.register_draft(run,workflow)
        try:
            registry.ready(run,workflow)
        except (ValueError,RuntimeError):
            registry.fail(run["run_id"])
            raise
        if old and old["revision"]==workflow.entries[run["channel"]].revision:
            registry.fail(old["run"]["run_id"],cancelled=True)
        self._pending[run["channel"]]=dict(run=run,revision=workflow.entries[run["channel"]].revision,check=deepcopy(check))
        return run

    def peek(self, channel, workflow):
        old = self._pending.get(channel)
        if old is None or old["revision"] != workflow.entries[channel].revision or workflow.entries[channel].running is not None:
            raise ValueError("No current READY manual selection")
        return deepcopy(old["run"])

    def take(self, run, registry, workflow):
        old=self._pending.pop(run["channel"],None)
        if old is None:return None
        if self._matches(old,run,workflow):
            return old["run"]
        # An unedited but different request supersedes READY; a stale revision
        # is retained as READY/STALE, not falsely marked trained.
        if old["revision"]==workflow.entries[run["channel"]].revision:
            registry.fail(old["run"]["run_id"],cancelled=True)
        return None

    def snapshot(self, workflow):
        return deepcopy({channel:dict(run_id=v["run"]["run_id"],candidate_ids=v["run"]["candidate_ids"],
                    status="READY" if v["revision"]==workflow.entries[channel].revision else "STALE",
                    mode=v["run"]["configuration"]["mode"],k=v["run"]["configuration"]["k"],
                    seed=v["run"]["configuration"]["seed"],gap=v["run"]["configuration"]["gap"],
                    **v["check"]) for channel,v in self._pending.items()})
