"""Bounded, offline model search on an immutable outer-training CV plan.

Selection statistics are conditional on this search; never independent test
performance. No fitted estimators or row-level predictions are retained.
"""
from itertools import product
from collections import Counter
import json
import math
import random
import statistics
from pathlib import Path

from xtrust.application.candidate_registry import digest
from xtrust.application.model_selection import preflight, locked_selection_protocol
from xtrust.science.model_catalog import models, configuration
from xtrust.science.imbalance import split_parameters
from xtrust.science.model_training import run_experiment
from xtrust.domain.locked_protocol import training_plan

OBJECTIVES = {"regression": {"MAE":"min","RMSE":"min","MSE":"min","R²":"max","MedAE":"min"},
              "classification":{"Balanced Accuracy":"max","F1 (macro)":"max","MCC":"max",
                                "G-Mean":"max","Accuracy":"max","Log Loss":"min"}}
STRATEGIES=("grid","random","bayesian")
MAX_TRIALS=24
MAX_FITS=240
MAX_POOL=512
MAX_MODELS=8

class SearchCancelled(ValueError): pass
class TrialPruned(ValueError): pass

def objectives(task):
    return list(OBJECTIVES.get(task,{}))

def preset(task, names):
    """Deterministic small, meaningful discrete spaces. Defaults for other fields."""
    catalog={m["key"]:m for m in models(task)}
    spaces={"ridge":{"alpha":[.01,.1,1.,10.]}, "lasso":{"alpha":[.001,.01,.1,1.]},
            "elasticnet":{"alpha":[.01,.1,1.],"l1_ratio":[.25,.75]},
            "logistic":{"C":[.1,1.,10.]}, "knn":{"n_neighbors":[3,5,9]},
            "svm":{"C":[.1,1.,10.],"kernel":["rbf","linear"]},
            "svr":{"C":[.1,1.,10.],"kernel":["rbf","linear"]},
            "gnb":{"var_smoothing":[1e-10,1e-9,1e-8]},
            "huber":{"alpha":[.0001,.01,.1]}, "quantile":{"alpha":[.001,.01,.1]},
            "mlp":{"width":[16,32],"alpha":[.0001,.01]},
            "dnn":{"width":[16,32],"learning_rate":[.001,.01]},
            "tree":{"max_depth":[3,5,10]}, "tree_reg":{"max_depth":[3,5,10]},
            "rf":{"n_estimators":[30,60],"max_depth":[3,8]},
            "extra":{"n_estimators":[30,60],"max_depth":[3,8]},
            "gboost":{"n_estimators":[30,60],"learning_rate":[.05,.1]},
            "hist":{"max_iter":[50,100],"learning_rate":[.05,.1]},
            "ada":{"n_estimators":[30,60],"learning_rate":[.05,.1]},
            "xgb":{"n_estimators":[30,60],"learning_rate":[.05,.1]},
            "lgbm":{"n_estimators":[30,60],"learning_rate":[.05,.1]},
            "cat":{"n_estimators":[30,60],"learning_rate":[.05,.1]},
            "linear":{}}
    if not isinstance(names,list) or len(set(names))!=len(names) or not names or any(n not in catalog for n in names):
        raise ValueError("Choose unique tabular models")
    return {n:{"space":spaces[n],"fixed":{}} for n in names}

def _pool(task,name,spec):
    if not isinstance(spec,dict) or set(spec)!={"space","fixed"}:
        raise ValueError("Each model requires space and fixed parameter maps")
    space,fixed=spec["space"],spec["fixed"]
    if not isinstance(space,dict) or not isinstance(fixed,dict) or set(space)&set(fixed) or "imbalance" in space:
        raise ValueError("Search and fixed parameters must be disjoint; imbalance is fixed")
    keys=sorted(space)
    if any(not isinstance(space[k],list) or not 1<=len(space[k])<=20 or
           any(type(v) not in (int,float,str) for v in space[k]) for k in keys):
        raise ValueError("Discrete search axes require 1–20 finite scalar values")
    if math.prod(len(space[k]) for k in keys)>MAX_POOL:
        raise ValueError("Search space exceeds 512 combinations per model")
    raw,imb=split_parameters(fixed)
    if not isinstance(raw,dict):raise ValueError("Fixed estimator parameters must be a map")
    result=[]; seen=set()
    for values in product(*(space[k] for k in keys)):
        # Invalid cross-parameter combinations fail closed, never silently skipped.
        params=configuration(task,name,{**raw,**dict(zip(keys,values))})
        params["imbalance"]=imb
        key=digest(params)
        if key in seen:raise ValueError("Duplicate normalized parameter combinations")
        seen.add(key);result.append(params)
    return result

def prepare_search(prepared,roles,registry,protocol,task,origin,strategy,objective,spaces,budget,search_seed,prune=False,patience=0):
    """No fitting; bind the exact approved data, plan and discrete space."""
    approval=registry.require(prepared,roles)
    plan=locked_selection_protocol(protocol)
    mode,k,seed,gap=(plan[x] for x in ("mode","k","seed","gap"))
    if mode in ("test","holdout","nested"):
        raise ValueError("Search requires approved non-nested CV on outer training")
    locked=training_plan(protocol,prepared,mode,k,seed,gap)
    if origin not in ("HPO","AUTOML") or strategy not in STRATEGIES or objective not in OBJECTIVES.get(task,{}):
        raise ValueError("Invalid search origin, strategy or objective")
    # QML JS integers arrive as doubles inside maps; bridge supplies typed ints.
    if type(budget) is not int or not 1<=budget<=MAX_TRIALS or type(search_seed) is not int or not 0<=search_seed<=2147483647:
        raise ValueError("Invalid trial budget or search seed")
    if type(prune) is not bool or type(patience) is not int or not 0<=patience<=10 or (origin=="AUTOML" and patience):
        raise ValueError("Invalid pruning/early stop policy; AutoML uses balanced budget")
    if not isinstance(spaces,dict) or not 1<=len(spaces)<=MAX_MODELS or (origin=="HPO" and len(spaces)!=1) or (origin=="AUTOML" and len(spaces)<2):
        raise ValueError("HPO requires one model; AutoML requires 2–8 models")
    if budget<len(spaces):raise ValueError("Trial budget must cover every selected model")
    pools={n:_pool(task,n,spec) for n,spec in sorted(spaces.items())}
    total=min(budget,sum(map(len,pools.values())))
    if total*len(locked["folds"])>MAX_FITS:raise ValueError("CV fit budget exceeds 240")
    if prune and len(locked["folds"])<3:raise ValueError("Pruning requires at least three locked folds")
    # All proposed estimator configurations undergo no-fit preflight before use.
    # The full pool is immutable; preflight each attempted trial in the worker.
    return dict(task=task,origin=origin,strategy=strategy,objective=objective,direction=OBJECTIVES[task][objective],
                mode=mode,k=k,seed=seed,gap=gap,search_seed=search_seed,budget=budget,planned_trials=total,
                prune=prune,patience=patience,folds=len(locked["folds"]),
                role_identity=roles.identity,pipeline_id=approval.identity,
                split_id=protocol.split_id,validation_id=protocol.validation_id,
                membership_sha256=digest([(sorted(f["train_ids"]),sorted(f["validation_ids"])) for f in locked["folds"]]),
                spaces=spaces,pool_sha256=digest(pools))

def _bayesian_index(pool, remaining, observations, rng):
    """Finite-pool Gaussian-process expected improvement (minimization).
    Seeded random warm-up; categorical axes one-hot, numeric axes scaled.
    """
    if len(observations)<3:return rng.choice(remaining)
    import numpy as np
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import Matern
    from scipy.stats import norm
    from threadpoolctl import threadpool_limits
    from sklearn.exceptions import ConvergenceWarning
    import warnings
    x=DictVectorizer(sparse=False).fit_transform([{k:v for k,v in p.items() if k!="imbalance"} for p in pool])
    lo=x.min(axis=0);scale=x.max(axis=0)-lo
    x=(x-lo)/np.where(scale==0,1,scale)
    idx=[i for i,_ in observations];y=np.array([v for _,v in observations])
    with threadpool_limits(limits=1), warnings.catch_warnings():
        warnings.simplefilter("ignore",ConvergenceWarning)
        gp=GaussianProcessRegressor(kernel=Matern(length_scale=1.,nu=2.5),alpha=1e-6,
                                    normalize_y=True,optimizer=None,random_state=0)
        gp.fit(x[idx],y)
        mean,std=gp.predict(x[remaining],return_std=True)
    improvement=y.min()-mean
    z=np.divide(improvement,std,out=np.zeros_like(std),where=std>1e-12)
    ei=np.where(std>1e-12,improvement*norm.cdf(z)+std*norm.pdf(z),np.maximum(improvement,0))
    return remaining[int(np.argmax(ei))]

def run_search(records, prepared, roles, registry, protocol, config, *, progress=None,cancelled=None):
    """Every completed trial uses the exact same locked fold membership."""
    expected=prepare_search(prepared,roles,registry,protocol,config["task"],config["origin"],config["strategy"],
              config["objective"],config["spaces"],config["budget"],config["search_seed"],config["prune"],config["patience"])
    if config!=expected:raise ValueError("Search configuration or approval changed")
    pools={n:_pool(config["task"],n,spec) for n,spec in sorted(config["spaces"].items())}
    pending={n:list(range(len(p))) for n,p in pools.items()}
    observed={n:[] for n in pools}; rng=random.Random(config["search_seed"])
    task,mode,k,seed,gap,obj=(config[x] for x in ("task","mode","k","seed","gap","objective"))
    direction=1 if config["direction"]=="min" else -1
    trials=[];best=None;no_improvement=0;stop="budget_exhausted" if config["planned_trials"]<sum(map(len,pools.values())) else "space_exhausted"
    def check_cancel():
        if cancelled and cancelled():raise SearchCancelled("Search cancelled; no partial ranking published")
    while len(trials)<config["planned_trials"]:
        for name in pools:
            if not pending[name] or len(trials)>=config["planned_trials"]:continue
            check_cancel()
            if progress:progress(len(trials),config["planned_trials"],name)
            strategy=config["strategy"]
            if strategy=="grid":index=pending[name][0];proposal="grid"
            elif strategy=="random":index=rng.choice(pending[name]);proposal="random"
            else:
                proposal="bayesian_expected_improvement" if len(observed[name])>=3 else "seeded_warmup"
                index=_bayesian_index(pools[name],pending[name],observed[name],rng)
            pending[name].remove(index)
            params=pools[name][index]; values=[]
            trial=dict(trial_id=len(trials)+1,model=name,parameters=params,proposal=proposal,
                       status="FAILED",score=None,fold_scores=[],reason=None,preflight_passed=False)
            def on_fold(summary):
                check_cancel()
                value=summary["metrics"].get(obj)
                if value is None or not math.isfinite(value):raise ValueError("Objective undefined on an approved fold")
                values.append(float(value))
                n=len(values)
                if config["prune"] and 2<=n<config["folds"]:
                    references=[statistics.mean(t["fold_scores"][:n])*direction for t in trials
                                if t["status"]=="COMPLETE" and t["model"]==name]
                    if len(references)>=2 and statistics.mean(values)*direction>statistics.median(references):
                        raise TrialPruned("Worse than median completed same-model prefix on identical folds")
            try:
                preflight(prepared,protocol,task,[{"name":name,"params":params}],mode,k,seed,gap)
                trial["preflight_passed"]=True
                r=run_experiment(records,prepared,task,name,mode,k,seed,gap,params,
                                 protocol,fold_observer=on_fold,cancelled=cancelled)
                membership=[(sorted(f["train_ids"]),sorted(f["evaluation_ids"])) for f in r["folds"]]
                if digest(membership)!=config["membership_sha256"] or r["outer_test_used"] or r["outer_validation_used"] or len(values)!=config["folds"]:
                    raise RuntimeError("Locked membership or evaluation isolation violated")
                if r["configured_parameters"]!=split_parameters(params)[0]:raise RuntimeError("Estimator configuration drift")
                score=statistics.mean(values)
                if r["fold_mean"].get(obj)!=score:raise RuntimeError("Trial objective evidence mismatch")
                trial.update(status="COMPLETE",score=score,fold_scores=values,
                             fold_sd=statistics.stdev(values) if len(values)>1 else None,
                             experiment_id=r["id"],experiment_sha256=digest(r),
                             membership_sha256=config["membership_sha256"],metrics=r["metrics"],
                             fold_mean=r["fold_mean"],fold_sd_metrics=r["fold_sd"],
                             fit_ms=r["fit_ms"],predict_ms=r["predict_ms"])
                observed[name].append((index,score*direction))
                if best is None or direction*score<direction*best["score"]:
                    best=trial;no_improvement=0
                else:no_improvement+=1
            except SearchCancelled:raise
            except TrialPruned as exc:trial.update(status="PRUNED",reason=str(exc),fold_scores=values)
            except (ValueError,ArithmeticError) as exc:
                check_cancel();trial.update(reason=str(exc),fold_scores=values)
            trials.append(trial)
            if config["patience"] and no_improvement>=config["patience"]:
                stop="search_patience";break
        if stop=="search_patience":break
    check_cancel()
    if progress:progress(len(trials),config["planned_trials"],"")
    complete=[t for t in trials if t["status"]=="COMPLETE"]
    ranked=sorted(complete,key=lambda t:(t["score"]*direction,t["trial_id"]))
    return dict(schema="xtrust-search-report-v1",kind="search",configuration=config,trials=trials,
                ranking=[t["trial_id"] for t in ranked],best_trial=ranked[0]["trial_id"] if ranked else None,
                status="COMPLETE" if ranked else "NO_VALID_TRIAL",stop_reason=stop,
                counts=dict(Counter(t["status"] for t in trials)),outer_validation_used=False,outer_test_used=False,
                limitations=["Conditional CV search evidence; not unbiased generalization or independent test.",
                             "Trial ranking uses mean over all identical folds; pruned/failed trials never rank. Structural leakage audit checks outer partition identities/keys only; no holdout fit or scoring.",
                             "No persisted fitted models, raw rows or predictions. No automatic Arena champion.",
                             "Bayesian search uses a local finite-pool Gaussian process, not Optuna/Hyperopt."])

def export_search(report,path):
    if not report or report.get("schema")!="xtrust-search-report-v1":raise ValueError("Search report required")
    with Path(path).open("x",encoding="utf-8") as stream:
        json.dump(report,stream,ensure_ascii=False,allow_nan=False,indent=2)
        stream.write("\n")
