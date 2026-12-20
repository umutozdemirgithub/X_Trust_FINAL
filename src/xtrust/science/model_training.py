"""S001B-03-C: bounded, deterministic supervised experiments. No model deserialization."""
import json
from importlib.metadata import version
import math
import platform
import statistics
import time
import uuid
import warnings
from datetime import datetime, timezone

from xtrust.science.preprocessing import prepare
from xtrust.science.validation import plan_validation
from xtrust.science.statistics import number
from xtrust.science.advanced_preprocessing import ORDERED
from xtrust.science.fitted_pipeline import digest
from xtrust.science.imbalance import (split_parameters, validate_context, categorical_indices, fit_imbalance_fold, weight_kwargs, imbalance_diagnostics, advice)

from xtrust.science.model_catalog import REG, CLS, BOOSTING, configuration, build, serial_params
REGRESSION = tuple(REG)
CLASSIFICATION = tuple(CLS)
MODES = ("holdout", "test", "kfold", "stratified", "group", "walk", "stratified_group", "sliding", "monte_carlo", "loo", "repeated", "nested")


def refit_fold(records, manifest, fold):
    """A fold never receives raw outer validation/test rows or other folds' learned assets."""
    train_ids, validation_ids = fold["train_ids"], fold["validation_ids"]
    for membership in (train_ids, validation_ids):
        if not membership or any(type(i) is not int or not 1 <= i <= len(records) for i in membership):
            raise ValueError("Invalid fold record IDs")
        if len(set(membership)) != len(membership):
            raise ValueError("Duplicate fold record IDs")
    tr, va = set(train_ids), set(validation_ids)
    if tr & va:
        raise ValueError("Overlapping fold membership")
    ids = sorted(tr | va)
    columns = manifest["source_columns"]
    index = lambda name: columns.index(name) if name is not None else -1
    result = prepare([records[i-1] for i in ids], columns, manifest["source_sha256"],
                     index(manifest["target"]), index(manifest["group_column"]),
                     manifest["split_mode"], *manifest["requested_percent"][:2], manifest["seed"],
                     False, manifest["pipeline_spec"], index(manifest.get("timestamp_column")), manifest.get("excluded_features", []),
                     identifier_column=index(manifest.get("identifier_column")),
                     fixed_fold=([j for j,i in enumerate(ids,1) if i in tr],
                                 [j for j,i in enumerate(ids,1) if i in va]))
    for part in result.partitions:
        result.partitions[part] = [(ids[j-1], row) for j,row in result.partitions[part]]
    if {i for i, _ in result.partitions["train"]} != tr or {i for i, _ in result.partitions["validation"]} != va or result.partitions["test"]:
        raise ValueError("Fold preprocessing changed membership")
    result.manifest["fold_provenance"] = {
        "train_ids_sha256": digest(sorted(tr)),
        "validation_ids_sha256": digest(sorted(va)),
        "fit_scope": result.manifest["fit_scope"],
        "test_rows_used": False,
    }
    return result


def _matrix(prepared, part, task):
    import numpy as np
    m=prepared.manifest
    target=m["target_output_index"]
    excluded={m.get("group_column"),m.get("timestamp_column")}
    indices=[j for j,c in enumerate(prepared.columns) if j!=target and c not in excluded]
    if not indices: raise ValueError("No model predictors remain")
    ids=[]; xs=[]; ys=[]
    for i,row in prepared.partitions[part]:
        values=[number(row[j]) for j in indices]
        if any(v is None for v in values):
            bad=prepared.columns[indices[values.index(None)]]
            raise ValueError(f"{bad}: nonnumeric or missing predictor. Impute/encode/drop it in Preprocessing.")
        y=number(row[target]) if task=="regression" else row[target]
        if y is None: raise ValueError("Regression requires finite numeric target")
        ids.append(i);xs.append(values);ys.append(y)
    if not ids: raise ValueError("Empty fitting/evaluation partition")
    return ids,np.asarray(xs,dtype=float),np.asarray(ys),[prepared.columns[j] for j in indices]


def _safe(value):
    x=float(value)
    return x if math.isfinite(x) else None


def _metrics(task,y,p,prob,labels,nfeatures,score=None,quantile=None):
    import numpy as np
    from scipy.stats import pearsonr, spearmanr
    from sklearn import metrics as m
    if task=="regression":
        e=y-p; mse=m.mean_squared_error(y,p)
        r2=m.r2_score(y,p,force_finite=False) if len(y)>1 and np.ptp(y)>0 else None
        denom=np.abs(y)+np.abs(p)
        return {"MAE":_safe(m.mean_absolute_error(y,p)),"MSE":_safe(mse),"RMSE":_safe(np.sqrt(mse)),
                "R²":_safe(r2) if r2 is not None else None,
                "Adjusted R²":None, # Out-of-sample residual degrees of freedom are not valid OLS adjusted R².
                "MAPE (%)":_safe(np.mean(np.abs(e/y))*100) if np.all(y!=0) else None,
                "SMAPE (%)":_safe(200*np.mean(np.divide(np.abs(e),denom,out=np.zeros_like(e),where=denom!=0))),
                "MedAE":_safe(m.median_absolute_error(y,p)),
                "Huber (δ=1)":_safe(np.mean(np.where(np.abs(e)<=1,.5*e**2,np.abs(e)-.5))),
                "Pearson":_safe(pearsonr(y,p).statistic) if len(y)>1 and np.ptp(y)>0 and np.ptp(p)>0 else None,
                "Spearman":_safe(spearmanr(y,p).statistic) if len(y)>1 and np.ptp(y)>0 and np.ptp(p)>0 else None,
                **({"Pinball Loss":_safe(m.mean_pinball_loss(y,p,alpha=quantile))} if quantile is not None else {})}
    if len(labels)>2:
        from xtrust.science.multiclass_metrics import evaluate
        return {**evaluate(y,p,labels,prob)["metrics"], **imbalance_diagnostics(y,p,labels)["metrics"]}
    pos=labels[1]; binary=(y==pos).astype(int)
    both=len(set(y))==2
    rank=prob if score is None else score
    pr=m.precision_recall_curve(binary,rank) if both else None
    return {"Accuracy":_safe(m.accuracy_score(y,p)),
            "Balanced Accuracy":_safe(m.balanced_accuracy_score(y,p)) if both else None,
            "Precision (macro)":_safe(m.precision_score(y,p,labels=labels,average="macro",zero_division=0)),
            "Recall (macro)":_safe(m.recall_score(y,p,labels=labels,average="macro",zero_division=0)),
            **{f"F1 ({a})":_safe(m.f1_score(y,p,labels=labels,average=a,zero_division=0)) for a in ("macro","micro","weighted")},
            "ROC-AUC":_safe(m.roc_auc_score(binary,rank)) if both else None,
            "PR-AUC (trapezoid)":_safe(m.auc(pr[1],pr[0])) if pr is not None else None,
            "Average Precision":_safe(m.average_precision_score(binary,rank)) if both else None,
            "MCC":_safe(m.matthews_corrcoef(y,p)) if both else None,
            "G-Mean":imbalance_diagnostics(y,p,labels)["metrics"]["G-Mean"],
            "Cohen's Kappa":_safe(m.cohen_kappa_score(y,p,labels=labels)) if both else None,
            "Log Loss":_safe(m.log_loss(binary,prob,labels=[0,1])) if prob is not None else None,
            "Brier Score":_safe(m.brier_score_loss(binary,prob)) if prob is not None else None}


def _charts(task, predictions, labels):
    import numpy as np
    from sklearn import metrics as m
    from scipy.stats import probplot
    y=np.asarray([r["actual"] for r in predictions]);p=np.asarray([r["predicted"] for r in predictions])
    def pairs(x,y,limit=500):
        ii=np.linspace(0,len(x)-1,min(limit,len(x))).astype(int)
        return [[float(x[i]),float(y[i])] for i in ii]
    if task=="regression":
        resid=y-p;low=float(min(y.min(),p.min()));high=float(max(y.max(),p.max()))
        counts,edges=np.histogram(resid,bins=min(20,max(2,int(np.sqrt(len(y))))))
        q=probplot(resid,fit=False) if len(y)>1 else ([],[])
        return {"actual":pairs(y,p),"residual":pairs(p,resid),"identity":[[low,low],[high,high]],
                "hist":pairs(edges[:-1],counts),"hist_end":float(edges[-1]),"qq":pairs(*q) if len(q[0]) else []}
    if len(labels)>2:
        from xtrust.science.multiclass_metrics import evaluate
        report=evaluate(y,p,labels,[r["probabilities"] for r in predictions])
        cm=np.asarray(report["confusion"]); denom=cm.sum(axis=1,keepdims=True)
        return {"confusion":cm.tolist(),"normalized":np.divide(cm,denom,out=np.zeros_like(cm,dtype=float),where=denom!=0).tolist(),"roc":[],"pr":[],"per_class":report["per_class"]}
    prob=np.asarray([r["probability"] if "probability" in r else r["decision_score"] for r in predictions]); binary=(y==labels[1]).astype(int)
    cm=m.confusion_matrix(y,p,labels=labels); denom=cm.sum(axis=1,keepdims=True)
    norm=np.divide(cm,denom,out=np.zeros_like(cm,dtype=float),where=denom!=0)
    result={"confusion":cm.tolist(),"normalized":norm.tolist(),"roc":[],"pr":[]}
    if len(set(y))==2:
        fpr,tpr,_=m.roc_curve(binary,prob);precision,recall,_=m.precision_recall_curve(binary,prob)
        result.update(roc=pairs(fpr,tpr),pr=pairs(recall[::-1],precision[::-1]))
    return result


def run_experiment(records,prepared,task,name,mode,k,seed,gap,param,protocol=None, *, fold_observer=None, cancelled=None):
    import numpy as np
    import sklearn, scipy, psutil
    from sklearn.exceptions import ConvergenceWarning
    from threadpoolctl import threadpool_limits
    if task not in ("regression","classification") or name not in (REGRESSION if task=="regression" else CLASSIFICATION):
        raise ValueError("Unsupported task/model")
    if mode not in MODES or not 2<=k<=10 or not 0<=seed<=2147483647 or not 0<=gap<=1000:
        raise ValueError("Invalid experiment configuration")
    if mode=="nested" and protocol is None: raise ValueError("Nested CV requires locked protocol")
    model_param, imbalance=split_parameters(param)
    chosen=configuration(task,name,model_param)
    m=prepared.manifest
    validate_context(imbalance,task,name,mode,m,chosen)
    if mode in ("stratified", "stratified_group") and task!="classification":raise ValueError("Stratified folds require classification")
    if m["split_mode"] in ("ordered","chronological") and mode not in ("holdout","test","walk","sliding"):
        raise ValueError("Chronological/ordered data requires holdout or verified walk-forward")
    from xtrust.science.temporal_preprocessing import TEMPORAL
    if any(s["method"] in TEMPORAL for s in m["pipeline_spec"]) and name=="dnn" and chosen.get("validation_fraction",0)>0:
        raise ValueError("Temporal preprocessing with DNN internal validation is not approved")
    if any(s["method"] in ORDERED for s in m["pipeline_spec"]):
        raise ValueError("Ordered fill is not supported by this model engine; use a stateless pipeline.")
    if any(s["kind"]=="exact_target_copy" for s in m["leakage_flags"]):
        raise ValueError("Exact target-copy feature detected; drop it and rerun preprocessing.")
    if len(records)>30000 or len(records)*len(m["source_columns"])>500000:
        raise ValueError("Model stage budget: 30,000 rows / 500,000 raw cells.")
    from xtrust.science.leakage_audit import require_safe
    require_safe(records, prepared, protocol)
    started=time.perf_counter();proc=psutil.Process();rss0=proc.memory_info().rss;cpu0=proc.cpu_times()
    labels=sorted({str(row[m["target_output_index"]]) for _,row in prepared.partitions["train"]}) if task=="classification" else []
    if task=="classification" and not 2<=len(labels)<=20:raise ValueError("Classification requires 2–20 training classes.")
    multi=len(labels)>2
    if multi and name=="svm":raise ValueError("Multiclass SVM score evaluation is not yet supported.")
    ts=m.get("timestamp_column")
    if protocol is not None:
        from xtrust.domain.locked_protocol import training_plan
        plan = training_plan(protocol, prepared, mode, k, seed, gap)
    else:
        plan=None if mode in ("holdout","test") else plan_validation(records,prepared,mode,k,seed,m["source_columns"].index(ts) if ts else -1,gap)
    if fold_observer is not None and (protocol is None or mode in ("holdout","test","nested")):
        raise ValueError("Fold observer requires locked ordinary CV")
    nested=None
    if mode=="nested":
        from xtrust.science.nested_training import run_nested
        if (task,name) not in {("regression","ridge"),("classification","logistic")}:
            raise ValueError("Nested CV currently supports Ridge and Logistic Regression")
        key="alpha" if name=="ridge" else "C"
        grid=[{**chosen,key:v} for v in (.1,1.,10.)]
        nested=run_nested(records,prepared,task,name,grid,protocol,k,seed)
    folds=plan["folds"] if plan else [None]
    predictions=[];summaries=[];notes=[];params={};importance=[];
    if m.get("preprocessing_mode",{}).get("decisions") and mode not in ("holdout","test"):
        notes.append("CV is conditional on the preprocessing draft selected using outer training; it is not independent policy selection or a nested policy evaluation.")
    quantile=chosen.get("quantile") if name=="quantile" else None
    with threadpool_limits(limits=1):
        for n,fold in enumerate(folds,1):
            if cancelled and cancelled():raise ValueError("Training cancelled")
            if nested: chosen=nested["folds"][n-1]["selected"]
            fit=refit_fold(records,m,fold) if fold else prepared
            if any(s["kind"]=="exact_target_copy" for s in fit.manifest["leakage_flags"]):
                raise ValueError("Exact target copy detected in fold training data")
            eval_part="validation" if fold or mode=="holdout" else "test"
            tr,x,y,features=_matrix(fit,"train",task); va,z,a,_=_matrix(fit,eval_part,task)
            if set(tr)&set(va) or (fold and (set(tr)!=set(fold["train_ids"]) or set(va)!=set(fold["validation_ids"]))):
                raise ValueError("Fold membership mismatch")
            if task=="classification" and (set(y)!=set(labels) or not set(a)<=set(labels)):
                raise ValueError("Missing training class or unknown evaluation class")
            if name=="knn" and len(x)*len(z)*len(features)>30_000_000:
                raise ValueError("KNN prediction work budget exceeded")
            chronological=mode=="walk" or m["split_mode"] in ("ordered","chronological")
            if name=="dnn" and chronological:
                order=np.argsort(tr); x=x[order]; y=y[order]; tr=[tr[i] for i in order]
            inner_split=None
            if name=="dnn" and chosen.get("validation_fraction",0)>0:
                from sklearn.model_selection import train_test_split
                indices=np.arange(len(tr))
                if chronological:
                    cut=len(tr)-int(np.ceil(len(tr)*chosen["validation_fraction"]))
                    it,iv=indices[:cut],indices[cut:]
                else:
                    from xtrust.science.validation import related_groups
                    from sklearn.model_selection import GroupShuffleSplit
                    cols=m["source_columns"]
                    group=cols.index(m["group_column"]) if m.get("group_column") else -1
                    target=cols.index(m["target"])
                    timestamp=cols.index(m["timestamp_column"]) if m.get("timestamp_column") else -1
                    dropped=set(m.get("excluded_features", [])) | {s["column"] for s in m["pipeline_spec"] if s["method"]=="drop"}
                    features_raw=[j for j in range(len(cols)) if j not in (target,timestamp) and j not in dropped]
                    groups=related_groups([records[i-1] for i in tr],features_raw,group)
                    if group<0 and all(len(g)==1 for g in groups):
                        it,iv=train_test_split(indices,test_size=chosen["validation_fraction"],random_state=seed,stratify=y if task=="classification" else None)
                    else:
                        if len(groups)<2: raise ValueError("Insufficient independent inner groups")
                        membership=np.empty(len(tr),dtype=int)
                        for gi,g in enumerate(groups): membership[g]=gi
                        candidates=GroupShuffleSplit(n_splits=64,test_size=chosen["validation_fraction"],random_state=seed)
                        feasible=[]
                        for t,v in candidates.split(indices,groups=membership):
                            if len(t)<2 or (task=="classification" and (set(y[t])!=set(labels) or set(y[v])!=set(labels))): continue
                            error=abs(len(v)/len(tr)-chosen["validation_fraction"])
                            if task=="classification": error+=sum(abs(np.mean(y[v]==label)-np.mean(y==label)) for label in labels)
                            feasible.append((error,t,v))
                        if not feasible: raise ValueError("No class-complete independent inner group split")
                        _,it,iv=min(feasible,key=lambda item:item[0])
                train_ids=[tr[i] for i in it]; valid_ids=[tr[i] for i in iv]
                if len(train_ids)<2: raise ValueError("Insufficient inner training rows")
                # Learn preprocessing exclusively from inner training rows.
                fit=refit_fold(records,m,{"train_ids":train_ids,"validation_ids":valid_ids+va})
                ti,tx,ty,features=_matrix(fit,"train",task)
                vi,vx,vy,_=_matrix(fit,"validation",task)
                lookup={v:i for i,v in enumerate(vi)}
                if set(ti)!=set(train_ids) or set(vi)!=set(valid_ids+va):
                    raise ValueError("Inner preprocessing changed partition membership")
                if task=="classification" and set(ty)!=set(labels): raise ValueError("Inner training lacks a class")
                ii=[lookup[v] for v in valid_ids]; ei=[lookup[v] for v in va]
                x=np.concatenate([tx,vx[ii]]); y=np.concatenate([ty,vy[ii]])
                z=vx[ei]; a=vy[ei]; tr=ti+valid_ids
                inner_split=(np.arange(len(ti)),np.arange(len(ti),len(tr)))
                if any(s["kind"]=="exact_target_copy" for s in fit.manifest["leakage_flags"]): raise ValueError("Inner target copy detected")
            imbalance_audit=None; weights=None
            if task=="classification" and imbalance["method"]!="none":
                categorical=categorical_indices(features,fit.manifest,x,imbalance["method"])
                sampled=fit_imbalance_fold(x,y,tr,imbalance,seed=seed,categorical=categorical)
                x,y,weights,imbalance_audit=sampled.x,sampled.y,sampled.weights,sampled.audit
            model=build(task,name,chosen,seed,len(x),len(features),len(labels));params=serial_params(model)
            fit_kwargs=weight_kwargs(model,weights)
            tick=time.perf_counter()
            with warnings.catch_warnings(record=True) as ws:
                warnings.simplefilter("always",ConvergenceWarning)
                # External estimators require stable integer class encoding; no evaluation rows enter fit.
                external=name in BOOSTING
                encoded=np.asarray([labels.index(v) for v in y]) if external and task=="classification" else y
                train_x,eval_x=x,z
                history={}
                if name=="xgb":
                    model.fit(train_x,encoded,eval_set=[(train_x,encoded)],verbose=False,**({"sample_weight_eval_set":[weights]} if weights is not None else {}),**fit_kwargs)
                    history=model.evals_result()["validation_0"]
                elif name=="lgbm":
                    import pandas as pd
                    from lightgbm import log_evaluation
                    names=[f"f{i}" for i in range(len(features))]
                    train_x=pd.DataFrame(x,columns=names);eval_x=pd.DataFrame(z,columns=names)
                    model.fit(train_x,encoded,eval_set=[(train_x,encoded)],eval_names=["train"],
                              eval_metric="rmse" if task=="regression" else ("multi_logloss" if multi else "binary_logloss"),
                              callbacks=[log_evaluation(0)],**({"eval_sample_weight":[weights]} if weights is not None else {}),**fit_kwargs)
                    history=model.evals_result_["train"]
                elif name=="cat":
                    model.fit(train_x,encoded,**fit_kwargs)
                    history=model.get_evals_result()["learn"]
                elif name=="dnn":
                    model.fit(train_x,encoded,chronological=chronological,split=inner_split)
                else:
                    model.fit(train_x,encoded,**fit_kwargs)
                fit_ms=(time.perf_counter()-tick)*1000
                predict_tick=time.perf_counter()
                pred=np.asarray(model.predict(eval_x)).reshape(-1)
                positive=1 if external else labels[1] if task=="classification" else None
                prob=model.predict_proba(eval_x)[:,[list(model.classes_).index(v) for v in (range(len(labels)) if external else labels)]] if multi else model.predict_proba(eval_x)[:,list(model.classes_).index(positive)] if task=="classification" and name!="svm" else None
                if external and task=="classification":
                    if not np.isin(pred,range(len(labels))).all():raise ValueError("Unexpected encoded prediction")
                    pred=np.asarray(labels)[pred.astype(int)]
                score=model.decision_function(z) if task=="classification" and name=="svm" else None
                predict_ms=(time.perf_counter()-predict_tick)*1000
            if name!="mlp" and any(issubclass(w.category,ConvergenceWarning) for w in ws):raise ValueError("Model did not converge; review scaling and parameters")
            notes.extend(str(w.message) for w in ws)
            if task=="regression" and not np.isfinite(pred).all():raise ValueError("Nonfinite predictions")
            if prob is not None and not np.isfinite(prob).all():raise ValueError("Nonfinite probabilities")
            if score is not None and not np.isfinite(score).all():raise ValueError("Nonfinite decision scores")
            metrics=_metrics(task,a,pred,prob,labels,len(features),score,quantile)
            raw_importance=getattr(model,"feature_importances_",None)
            fold_importance={f:float(v) for f,v in zip(features,raw_importance)} if raw_importance is not None and np.isfinite(raw_importance).all() else {}
            importance.append(fold_importance)
            summary={"fold":n,"train_count":len(tr),"evaluation_count":len(va),"train_ids":tr,"evaluation_ids":va,
                    "fit_scope":"fold_train_only" if fold else "outer_train_only","metrics":metrics,"features":features,
                    "fold_provenance":fit.manifest.get("fold_provenance"),
                    "pipeline_fit_sha256":digest({"steps":[{k:v for k,v in step.items() if k not in ("changed_cells_or_rows","unseen","fallback_counts")} for step in fit.manifest["steps"]],"fit_assets":fit.fit_assets}),
                    "elapsed_ms":round((time.perf_counter()-tick)*1000,2),"fit_ms":round(fit_ms,2),"predict_ms":round(predict_ms,2),"native_importance":fold_importance}
            if any(s["method"] in TEMPORAL for s in fit.manifest["pipeline_spec"]):
                summary["temporal_steps"]=[s for s in fit.manifest["steps"] if s["method"] in TEMPORAL]
            if imbalance_audit is not None: summary["imbalance"]=imbalance_audit
            if task=="classification": summary["class_diagnostics"]=imbalance_diagnostics(a,pred,labels)
            if name=="dnn":
                summary["training_loss"]={"metric":"DNN train loss (scaled MSE or cross entropy)","scope":"fold_train_only" if fold else "outer_train_only","values":model.loss_curve_}
                summary["internal_validation"]={"scope":"inner_train_only_preprocessing","chronological":chronological,"train_ids":[tr[i] for i in model.internal_train_indices_],"validation_ids":[tr[i] for i in model.internal_validation_indices_],"best_epoch":getattr(model,"best_epoch_",None),"hidden_widths":model.hidden_widths_}
                summary["validation_loss"]={"values":model.validation_loss_curve_}
                summary["learning_rate"]={"values":model.learning_rate_curve_}
                summary["training_control"]={"epochs_completed":len(model.loss_curve_),"epoch_budget":model.params["epochs"],"best_epoch":getattr(model,"best_epoch_",None),"early_stopped":len(model.loss_curve_)<model.params["epochs"]}
            if name=="mlp":
                summary["training_loss"]={"metric":"Training objective (sklearn MLP)","values":[float(v) for v in model.loss_curve_]}
            if name in BOOSTING:
                metric_name={"xgb":"rmse" if task=="regression" else ("mlogloss" if multi else "logloss"),
                             "lgbm":"rmse" if task=="regression" else ("multi_logloss" if multi else "binary_logloss"),
                             "cat":"RMSE" if task=="regression" else ("MultiClass" if multi else "Logloss")}[name]
                curve=[float(v) for v in history[metric_name]]
                if not curve or not np.isfinite(curve).all():raise ValueError("Nonfinite boosting training history")
                summary["training_loss"]={"metric":"RMSE" if task=="regression" else "Log Loss",
                                          "scope":"fold_train_only","values":curve}
            summaries.append(summary)
            if fold_observer is not None:fold_observer(summary)
            for j,i in enumerate(va):
                predictions.append({"record":i,"fold":n,"actual":a[j].item(),"predicted":pred[j].item(),
                                    **({"probabilities":prob[j].tolist()} if multi else {"probability":float(prob[j])} if prob is not None else {}),
                                    **({"decision_score":float(score[j])} if score is not None else {})})
    all_y=np.asarray([r["actual"] for r in predictions]);all_p=np.asarray([r["predicted"] for r in predictions])
    all_prob=np.asarray([r["probabilities" if multi else "probability"] for r in predictions]) if task=="classification" and name!="svm" else None
    all_score=np.asarray([r["decision_score"] for r in predictions]) if name=="svm" else None
    aggregate=_metrics(task,all_y,all_p,all_prob,labels,len(summaries[0]["features"]),all_score,quantile)
    mean={};sd={}
    for metric in aggregate:
        values=[s["metrics"][metric] for s in summaries if s["metrics"][metric] is not None]
        mean[metric]=statistics.mean(values) if len(values)==len(summaries) else None
        sd[metric]=statistics.stdev(values) if len(values)==len(summaries) and len(values)>1 else None
    advisor=["Review exact feature/target semantics; heuristic leakage flags cannot certify absence of leakage.",
             "Keep the outer test locked during model selection. Repeated evaluation on test invalidates its independence.",
             "MAPE is undefined when actual values contain zeros; use MAE/RMSE/SMAPE." if task=="regression" else
             "Use macro F1 and balanced accuracy when classes are imbalanced; inspect the confusion matrix."]
    if task=="classification":
        counts=[sum(r[m["target_output_index"]]==label for _,r in prepared.partitions["train"]) for label in labels]
        if min(counts)/sum(counts)<.25:advisor.append("Training class imbalance detected; review class-aware measures.")
    if m["leakage_flags"]:advisor.append("Review unique predictors/identifiers highlighted by the preprocessing auditor.")
    if name=="mlp":advisor.append("MLP training objective is not validation loss. Epoch limit warnings indicate convergence is not established.")
    if name in ("mlp","svm","svr","knn","huber","lasso","elasticnet","logistic"):
        advisor.append("Scale continuous predictors inside each training fold; model fit can be sensitive to feature units.")
    if name=="svm":advisor.append("SVM uses raw decision scores for ROC/PR; Log Loss and Brier Score are N/A without calibrated probabilities. Fold mean AUC is preferable to pooled AUC when decision score scales differ.")
    if name=="quantile":advisor.append("Quantile regression estimates conditional quantile, not necessarily the conditional mean. Pinball Loss is scored at the requested quantile.")
    if name in ("rf","extra","gboost","ada","tree","tree_reg","hist"):
        advisor.append("Review max depth, leaf size and number of trees/iterations on validation data; larger models may overfit.")
    if name in BOOSTING:
        advisor.append("Boosting uses CPU, one thread and train-only objective history; no early stopping or tuning on validation/test. Compare depth, iterations and learning rate on validation data.")
    common=set.intersection(*(set(d) for d in importance)) if importance else set()
    ranked=sorted(((f,statistics.mean(d[f] for d in importance)) for f in common),key=lambda p:(-p[1],p[0]))
    method={"xgb":"XGBoost gain (normalized)","lgbm":"LightGBM split count",
            "cat":"CatBoost PredictionValuesChange"}.get(name,"native impurity/ensemble feature_importances_")
    importance_info={"method":method+" (descriptive, not causal)","common_features":len(common),"folds":len(summaries),"available":bool(common),"ranked":[list(v) for v in ranked]}
    charts=_charts(task,predictions,labels)
    if task=="classification":
        diagnostics=imbalance_diagnostics(all_y,all_p,labels)
        charts["class_recall"]=[[r["label"],r["recall"]] for r in diagnostics["per_class"] if r["recall"] is not None]
        if imbalance["method"]!="none":
            charts["imbalance_before"]=[[f'{f["fold"]} · {label}',count] for f in summaries for label,count in f["imbalance"]["before"].items()]
            charts["imbalance_after"]=[[f'{f["fold"]} · {label}',count] for f in summaries for label,count in f["imbalance"]["after"].items()]
            advisor.extend(advice(summaries[0]["imbalance"]["before"]))
    charts["importance"]=[list(v) for v in ranked[:20]]
    charts["fit_times"]=[[str(f["fold"]),f["fit_ms"]] for f in summaries]
    charts["predict_times"]=[[str(f["fold"]),f["predict_ms"]] for f in summaries]
    if name in (*BOOSTING,"mlp","dnn"):
        curves=[f["training_loss"]["values"] for f in summaries]
        # Equal fold weighting; only iterations present in every fold.
        charts["training_loss"]=[[i+1,statistics.mean(c[i] for c in curves)] for i in range(min(map(len,curves)))]
    if name=="dnn":
        for key in ("validation_loss","learning_rate"):
            curves=[f[key]["values"] for f in summaries]
            charts[key]=[[i+1,statistics.mean(c[i] for c in curves)] for i in range(min(map(len,curves)))]
    cpu1=proc.cpu_times()
    result={"schema":"xtrust-experiment-v1","id":uuid.uuid4().hex,"created_utc":datetime.now(timezone.utc).isoformat(),
            "source_sha256":m["source_sha256"],"target":m["target"],"task":task,"model":name,"mode":mode,
            "seed":seed,"parameter":param,"configured_parameters":chosen,"model_label":(REG if task=="regression" else CLS)[name][0],"model_params":params,"labels":labels,"positive_label":labels[1] if len(labels)==2 else None,
            "outer_counts":m["counts"],"outer_test_used":mode=="test","outer_validation_used":mode=="holdout",
            "identifier_column":m.get("identifier_column"),"excluded_features":m.get("excluded_features", []),"pipeline_spec":m["pipeline_spec"],"preprocessing_mode":m.get("preprocessing_mode"),"outer_configuration":{key:m[key] for key in ("source_columns","group_column","timestamp_column","split_mode","seed","requested_percent","deduplicate")},
            "cv_k":k if plan else None,"gap":gap if mode in ("walk","sliding") else 0,
            "folds":summaries,"metrics":aggregate,"fold_mean":mean,"fold_sd":sd,"predictions":predictions,
            "charts":charts,"importance":importance_info,"fit_ms":round(sum(f["fit_ms"] for f in summaries),2),"predict_ms":round(sum(f["predict_ms"] for f in summaries),2),"advisor":advisor,"warnings":list(dict.fromkeys(notes)),
            "elapsed_ms":round((time.perf_counter()-started)*1000,2),
            "rss_before_mib":round(rss0/1048576,2),"rss_after_mib":round(proc.memory_info().rss/1048576,2),
            "process_cpu_seconds":round(cpu1.user+cpu1.system-cpu0.user-cpu0.system,3),
            "environment":{"python":platform.python_version(),"platform":platform.platform(),"sklearn":sklearn.__version__,"numpy":np.__version__,"scipy":scipy.__version__,**({"boosting_library": {"xgb":"xgboost","lgbm":"lightgbm","cat":"catboost"}[name],"boosting_version":version({"xgb":"xgboost","lgbm":"lightgbm","cat":"catboost"}[name])} if name in BOOSTING else {})},
            "limitations":["Adjusted R² intentionally N/A for out-of-sample evaluation.",
                           "Pooled metrics and fold mean/SD are distinct; fold SD is descriptive, not a confidence interval.",
                           "Binary positive class is lexicographically second training label; multiclass metrics use explicit label alignment.",
                           "No hyperparameter search, persistent executable model or inference in stage C."]}
    if task=="classification": result.update(imbalance_configuration=imbalance,class_diagnostics=diagnostics)
    if nested:
        result["nested_search"]=nested
        result["configured_parameters"]=None
        result["model_params"]=None
        result["limitations"][-1]="Bounded nested grid search; no persistent executable model or inference."
    if protocol is not None:
        result.update(split_id=protocol.split_id, validation_id=protocol.validation_id)
    json.dumps(result,allow_nan=False)
    return result
