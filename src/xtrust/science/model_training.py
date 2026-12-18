"""S001B-03-A: bounded, deterministic supervised experiments. No model deserialization."""
import json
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

REGRESSION = ("linear", "ridge", "lasso", "elasticnet")
CLASSIFICATION = ("logistic", "knn", "tree")
MODES = ("holdout", "test", "kfold", "stratified", "group", "walk")


def refit_fold(records, manifest, fold):
    """A fold never receives raw outer validation/test rows or other folds' learned assets."""
    tr, va = set(fold["train_ids"]), set(fold["validation_ids"])
    ids = sorted(tr | va)
    columns = manifest["source_columns"]
    index = lambda name: columns.index(name) if name is not None else -1
    result = prepare([records[i-1] for i in ids], columns, manifest["source_sha256"],
                     index(manifest["target"]), index(manifest["group_column"]),
                     manifest["split_mode"], *manifest["requested_percent"][:2], manifest["seed"],
                     False, manifest["pipeline_spec"], index(manifest.get("timestamp_column")),
                     fixed_fold=([j for j,i in enumerate(ids,1) if i in tr],
                                 [j for j,i in enumerate(ids,1) if i in va]))
    for part in result.partitions:
        result.partitions[part] = [(ids[j-1], row) for j,row in result.partitions[part]]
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


def _model(task, name, param, seed, n):
    from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet, LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.tree import DecisionTreeClassifier
    if name=="linear": return LinearRegression()
    if name=="ridge": return Ridge(alpha=param)
    if name=="lasso": return Lasso(alpha=param,max_iter=5000,random_state=seed)
    if name=="elasticnet": return ElasticNet(alpha=param,l1_ratio=.5,max_iter=5000,random_state=seed)
    if name=="logistic": return LogisticRegression(C=param,max_iter=2000,random_state=seed)
    if name=="knn":
        if int(param)!=param or not 1<=param<=min(n,50): raise ValueError("KNN requires integer k <= training rows and <=50")
        return KNeighborsClassifier(n_neighbors=int(param),n_jobs=1)
    if name=="tree":
        if int(param)!=param or not 1<=param<=30: raise ValueError("Tree depth must be an integer 1–30")
        return DecisionTreeClassifier(max_depth=int(param),random_state=seed)
    raise ValueError("Unsupported model")


def _safe(value):
    x=float(value)
    return x if math.isfinite(x) else None


def _metrics(task,y,p,prob,labels,nfeatures):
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
                "Spearman":_safe(spearmanr(y,p).statistic) if len(y)>1 and np.ptp(y)>0 and np.ptp(p)>0 else None}
    pos=labels[1]; binary=(y==pos).astype(int)
    both=len(set(y))==2
    pr=m.precision_recall_curve(binary,prob) if both else None
    return {"Accuracy":_safe(m.accuracy_score(y,p)),
            "Balanced Accuracy":_safe(m.balanced_accuracy_score(y,p)) if both else None,
            "Precision (macro)":_safe(m.precision_score(y,p,labels=labels,average="macro",zero_division=0)),
            "Recall (macro)":_safe(m.recall_score(y,p,labels=labels,average="macro",zero_division=0)),
            **{f"F1 ({a})":_safe(m.f1_score(y,p,labels=labels,average=a,zero_division=0)) for a in ("macro","micro","weighted")},
            "ROC-AUC":_safe(m.roc_auc_score(binary,prob)) if both else None,
            "PR-AUC (trapezoid)":_safe(m.auc(pr[1],pr[0])) if pr is not None else None,
            "Average Precision":_safe(m.average_precision_score(binary,prob)) if both else None,
            "MCC":_safe(m.matthews_corrcoef(y,p)) if both else None,
            "Cohen's Kappa":_safe(m.cohen_kappa_score(y,p,labels=labels)) if both else None,
            "Log Loss":_safe(m.log_loss(binary,prob,labels=[0,1])),
            "Brier Score":_safe(m.brier_score_loss(binary,prob))}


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
    prob=np.asarray([r["probability"] for r in predictions]); binary=(y==labels[1]).astype(int)
    cm=m.confusion_matrix(y,p,labels=labels); denom=cm.sum(axis=1,keepdims=True)
    norm=np.divide(cm,denom,out=np.zeros_like(cm,dtype=float),where=denom!=0)
    result={"confusion":cm.tolist(),"normalized":norm.tolist(),"roc":[],"pr":[]}
    if len(set(y))==2:
        fpr,tpr,_=m.roc_curve(binary,prob);precision,recall,_=m.precision_recall_curve(binary,prob)
        result.update(roc=pairs(fpr,tpr),pr=pairs(recall[::-1],precision[::-1]))
    return result


def run_experiment(records,prepared,task,name,mode,k,seed,gap,param):
    import numpy as np
    import sklearn, scipy, psutil
    from sklearn.exceptions import ConvergenceWarning
    from threadpoolctl import threadpool_limits
    if task not in ("regression","classification") or name not in (REGRESSION if task=="regression" else CLASSIFICATION):
        raise ValueError("Unsupported task/model")
    if mode not in MODES or not 2<=k<=10 or not 0<=seed<=2147483647 or not 0<=gap<=1000 or not math.isfinite(param) or not 0<param<=1000:
        raise ValueError("Invalid experiment configuration")
    m=prepared.manifest
    if mode=="stratified" and task!="classification":raise ValueError("Stratified folds require classification")
    if m["split_mode"] in ("ordered","chronological") and mode not in ("holdout","test","walk"):
        raise ValueError("Chronological/ordered data requires holdout or verified walk-forward")
    if any(s["method"] in ORDERED for s in m["pipeline_spec"]):
        raise ValueError("Ordered fill is not supported by this model engine; use a stateless pipeline.")
    if any(s["kind"]=="exact_target_copy" for s in m["leakage_flags"]):
        raise ValueError("Exact target-copy feature detected; drop it and rerun preprocessing.")
    if len(records)>30000 or len(records)*len(m["source_columns"])>500000:
        raise ValueError("Model stage budget: 30,000 rows / 500,000 raw cells.")
    started=time.perf_counter();proc=psutil.Process();rss0=proc.memory_info().rss;cpu0=proc.cpu_times()
    labels=sorted({str(row[m["target_output_index"]]) for _,row in prepared.partitions["train"]}) if task=="classification" else []
    if task=="classification" and len(labels)!=2:raise ValueError("Stage A supports exactly two outer-training classes; multiclass/multilabel comes later.")
    ts=m.get("timestamp_column")
    plan=None if mode in ("holdout","test") else plan_validation(records,prepared,mode,k,seed,m["source_columns"].index(ts) if ts else -1,gap)
    folds=plan["folds"] if plan else [None]
    predictions=[];summaries=[];notes=[];params={}
    with threadpool_limits(limits=1):
        for n,fold in enumerate(folds,1):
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
            model=_model(task,name,param,seed,len(x));params=model.get_params()
            tick=time.perf_counter()
            with warnings.catch_warnings(record=True) as ws:
                warnings.simplefilter("always",ConvergenceWarning)
                model.fit(x,y)
                pred=model.predict(z)
                prob=model.predict_proba(z)[:,list(model.classes_).index(labels[1])] if task=="classification" else None
            if any(issubclass(w.category,ConvergenceWarning) for w in ws):raise ValueError("Model did not converge; review scaling and parameters")
            notes.extend(str(w.message) for w in ws)
            if task=="regression" and not np.isfinite(pred).all():raise ValueError("Nonfinite predictions")
            metrics=_metrics(task,a,pred,prob,labels,len(features))
            summary={"fold":n,"train_count":len(tr),"evaluation_count":len(va),"train_ids":tr,"evaluation_ids":va,
                    "fit_scope":"fold_train_only" if fold else "outer_train_only","metrics":metrics,"features":features,
                    "pipeline_fit_sha256":digest({"steps":[{k:v for k,v in step.items() if k not in ("changed_cells_or_rows","unseen","fallback_counts")} for step in fit.manifest["steps"]],"fit_assets":fit.fit_assets}),
                    "elapsed_ms":round((time.perf_counter()-tick)*1000,2)}
            summaries.append(summary)
            for j,i in enumerate(va):
                predictions.append({"record":i,"fold":n,"actual":a[j].item(),"predicted":pred[j].item(),
                                    **({"probability":float(prob[j])} if prob is not None else {})})
    all_y=np.asarray([r["actual"] for r in predictions]);all_p=np.asarray([r["predicted"] for r in predictions])
    all_prob=np.asarray([r["probability"] for r in predictions]) if task=="classification" else None
    aggregate=_metrics(task,all_y,all_p,all_prob,labels,len(summaries[0]["features"]))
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
    cpu1=proc.cpu_times()
    result={"schema":"xtrust-experiment-v1","id":uuid.uuid4().hex,"created_utc":datetime.now(timezone.utc).isoformat(),
            "source_sha256":m["source_sha256"],"target":m["target"],"task":task,"model":name,"mode":mode,
            "seed":seed,"parameter":param,"model_params":params,"labels":labels,"positive_label":labels[1] if labels else None,
            "outer_counts":m["counts"],"outer_test_used":mode=="test","outer_validation_used":mode=="holdout",
            "pipeline_spec":m["pipeline_spec"],"outer_configuration":{key:m[key] for key in ("source_columns","group_column","timestamp_column","split_mode","seed","requested_percent","deduplicate")},
            "cv_k":k if plan else None,"gap":gap if mode=="walk" else 0,
            "folds":summaries,"metrics":aggregate,"fold_mean":mean,"fold_sd":sd,"predictions":predictions,
            "charts":_charts(task,predictions,labels),"advisor":advisor,"warnings":list(dict.fromkeys(notes)),
            "elapsed_ms":round((time.perf_counter()-started)*1000,2),
            "rss_before_mib":round(rss0/1048576,2),"rss_after_mib":round(proc.memory_info().rss/1048576,2),
            "process_cpu_seconds":round(cpu1.user+cpu1.system-cpu0.user-cpu0.system,3),
            "environment":{"python":platform.python_version(),"platform":platform.platform(),"sklearn":sklearn.__version__,"numpy":np.__version__,"scipy":scipy.__version__},
            "limitations":["Adjusted R² intentionally N/A for out-of-sample evaluation.",
                           "Pooled metrics and fold mean/SD are distinct; fold SD is descriptive, not a confidence interval.",
                           "Binary classification only; positive class is lexicographically second training label.",
                           "No hyperparameter search, persistent executable model or inference in stage A."]}
    json.dumps(result,allow_nan=False)
    return result
