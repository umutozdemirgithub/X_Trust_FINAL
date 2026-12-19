"""Approved preprocessing and locked-fold feature training gateway."""
import json
import hashlib
import uuid
import statistics
import time
from datetime import datetime, timezone
from dataclasses import dataclass
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.science.model_training import refit_fold, _matrix, _metrics, _charts
from xtrust.science.feature_fold import fit_feature_fold, validate_feature_steps
from xtrust.science.feature_replay import freeze_feature_fold
from xtrust.science.feature_advisor import feature_advisor
from xtrust.science.feature_stability import selection_stability
from xtrust.science.model_catalog import configuration, build, REG, CLS
from xtrust.science.leakage_audit import require_safe
from threadpoolctl import threadpool_limits
from sklearn.metrics import mean_absolute_error, balanced_accuracy_score
import numpy as np


@dataclass(frozen=True)
class FeatureApproval:
    snapshot: str

    @property
    def identity(self):
        return hashlib.sha256(self.snapshot.encode()).hexdigest()


def approve_feature_steps(prepared, roles, registry, protocol, steps):
    approval = registry.require(prepared, roles)
    if not isinstance(protocol, LockedProtocol) or not protocol.validation_json:
        raise ValueError('Locked validation required')
    plan = json.loads(protocol.validation_json)['plan']
    if LockedProtocol.from_prepared(prepared).with_validation(plan) != protocol:
        raise ValueError('Locked validation mismatch')
    mode=plan['mode']
    validate_feature_steps(steps, protocol='chronological' if mode in ('walk','sliding') else 'group' if mode in ('group','stratified_group') else 'iid')
    return FeatureApproval(json.dumps([approval.identity, registry.revision, protocol.validation_id, steps], sort_keys=True, separators=(',', ':'), allow_nan=False))


def run_feature_training(records, prepared, roles, registry, protocol, steps, task, *, feature_approval=None, model_name=None, parameters=None):
    approval = registry.require(prepared, roles)
    if not isinstance(protocol, LockedProtocol) or not protocol.validation_json:
        raise ValueError('Locked validation required')
    plan = json.loads(protocol.validation_json)['plan']
    if LockedProtocol.from_prepared(prepared).with_validation(plan) != protocol:
        raise ValueError('Locked validation mismatch')
    if feature_approval != approve_feature_steps(prepared, roles, registry, protocol, steps):
        raise ValueError('Current feature approval required')
    mode = plan['mode']
    if mode not in ('kfold', 'stratified', 'group', 'stratified_group', 'walk', 'sliding') or task not in ('regression','classification'):
        raise ValueError('Unsupported feature training protocol or task')
    if mode in ('stratified', 'stratified_group') and task != 'classification':
        raise ValueError('Stratified validation requires classification')
    temporal = mode in ('walk', 'sliding')
    grouped = mode in ('group', 'stratified_group')
    if prepared.manifest['split_mode'] in ('ordered', 'chronological') and not temporal:
        raise ValueError('Temporal validation required')
    from xtrust.application.preprocessing import plan_validation
    if grouped or temporal:
        timestamp = prepared.manifest.get('timestamp_column')
        idx = prepared.manifest['source_columns'].index(timestamp) if timestamp else -1
        expected = plan_validation(records, prepared, mode, plan.get('k',len(plan['folds'])), plan['seed'], idx, plan['gap'], **({'window': plan['window']} if plan.get('window') is not None else {}))
        if expected['folds'] != plan['folds']:
            raise ValueError('Advanced validation membership mismatch')
    require_safe(records, prepared, protocol)
    model_name = model_name or ('ridge' if task == 'regression' else 'logistic')
    if model_name == 'dnn':
        raise ValueError('DNN feature gateway not supported')
    chosen = configuration(task, model_name, {} if parameters is None else parameters)
    results = []
    predictions = []
    selection_records = []
    global_labels = sorted({r[prepared.manifest["target_output_index"]] for _, r in prepared.partitions["train"]}) if task == "classification" else []
    started = time.perf_counter()
    for fold in plan['folds']:
        p = refit_fold(records, prepared.manifest, fold)
        ti,a,y,cols = _matrix(p,'train',task)
        vi,b,z,other = _matrix(p,'validation',task)
        if cols != other: raise ValueError('Feature schema mismatch')
        f = fit_feature_fold(np.concatenate((a,b)),cols,np.concatenate((y,z)),range(len(a)),range(len(a),len(a)+len(b)),steps, protocol="chronological" if temporal else "group" if grouped else "iid")
        frozen = freeze_feature_fold(f)
        selection_records.append([(i, tuple(obj.columns), tuple(obj.names)) for i, obj in enumerate(f["fitted"]) if steps[i]["kind"] in ("filter", "statistical", "recursive", "model", "shadow") and not any(step["kind"] == "reduction" for step in steps[:i])])
        labels = np.unique(y) if task == 'classification' else None
        if labels is not None and (len(labels) < 2 or not set(z) <= set(labels)):
            raise ValueError('Missing training class or unknown evaluation class')
        fit_y = np.searchsorted(labels, y) if labels is not None else y
        model = build(task, model_name, chosen, plan['seed'], len(y), len(f['columns']), len(labels) if labels is not None else 2)
        if labels is not None and list(labels) != global_labels:
            raise ValueError('Fold class schema mismatch')
        with threadpool_limits(limits=1):
            tick = time.perf_counter()
            model.fit(f['train'], fit_y)
            fit_ms = (time.perf_counter()-tick)*1000
            tick = time.perf_counter()
            pred = model.predict(f['validation'])
            prob = model.predict_proba(f['validation']) if labels is not None and hasattr(model, 'predict_proba') else None
            if labels is not None and prob is None:
                raise ValueError('Feature result contract requires classification probabilities')
            predict_ms = (time.perf_counter()-tick)*1000
        if labels is not None:
            pred = labels[np.asarray(pred, dtype=int)]
        score=mean_absolute_error(z,pred) if task=='regression' else balanced_accuracy_score(z,pred)
        if prob is not None and len(labels)==2: prob=prob[:,1]
        metrics = _metrics(task,z,pred,prob,global_labels,len(f['columns']))
        n=len(results)+1
        results.append(dict(fold=n,train_ids=ti,validation_ids=vi,evaluation_ids=vi,train_count=len(ti),evaluation_count=len(vi),columns=list(f['columns']),features=list(f['columns']),feature_manifest=frozen,feature_diagnostics={"before_count":len(cols),"after_count":len(f["columns"]),"advisor":feature_advisor(a,cols,mode="smart_guided"),"reduction":[{"step":i+1,"method":obj.method,"ratios":list(obj.explained_variance_ratio)} for i,obj in enumerate(f["fitted"]) if hasattr(obj,"explained_variance_ratio")]},score=float(score),metrics=metrics,fit_ms=fit_ms,predict_ms=predict_ms,fit_scope='fold_train_only'))
        for j,record in enumerate(vi):
            row=dict(record=record,fold=n,actual=z[j].item(),predicted=pred[j].item())
            if prob is not None: row.update({'probability':float(prob[j])} if len(labels)==2 else {'probabilities':prob[j].tolist()})
            predictions.append(row)
    aggregate=_metrics(task,np.asarray([r['actual'] for r in predictions]),np.asarray([r['predicted'] for r in predictions]),np.asarray([r['probability' if len(global_labels)==2 else 'probabilities'] for r in predictions]) if global_labels else None,global_labels,len(results[0]['columns']))
    means={k:statistics.mean([f['metrics'][k] for f in results]) if all(f['metrics'][k] is not None for f in results) else None for k in aggregate}
    sd={k:statistics.stdev([f['metrics'][k] for f in results]) if means[k] is not None and len(results)>1 else None for k in aggregate}
    charts=_charts(task,predictions,global_labels)
    charts.update(importance=[],fit_times=[[str(f['fold']),f['fit_ms']] for f in results],predict_times=[[str(f['fold']),f['predict_ms']] for f in results])
    charts['feature_count_before']=[[str(f['fold']),f['feature_diagnostics']['before_count']] for f in results]
    charts['feature_count_after']=[[str(f['fold']),f['feature_diagnostics']['after_count']] for f in results]
    charts['feature_variance_ratio']=[[f"F{f['fold']}/S{r['step']}/C{i+1}",v] for f in results for r in f['feature_diagnostics']['reduction'] for i,v in enumerate(r['ratios'])][:100]
    stability = []
    for i, universe, _ in selection_records[0]:
        matches = [next((entry for entry in records if entry[0] == i), None) for records in selection_records]
        if len(matches) < 2 or any(entry is None or entry[1] != universe for entry in matches):
            stability.append({"step": i+1, "status": "incomparable_schema"})
            continue
        stability.append({"step": i+1, "status": "available", "scope": "fold_train_only", **selection_stability(universe, [entry[2] for entry in matches])})
    charts["feature_selection_frequency"] = [[f"S{item['step']}/{name}", value] for item in stability if item["status"] == "available" for name, value in item["frequency"].items()][:100]
    return dict(selection_stability=stability,schema="xtrust-experiment-v1",id=uuid.uuid4().hex,created_utc=datetime.now(timezone.utc).isoformat(),target=prepared.manifest["target"],source_sha256=prepared.manifest["source_sha256"],model_label=(REG if task=="regression" else CLS)[model_name][0],seed=plan["seed"],split_id=protocol.split_id,outer_validation_used=False,task=task,model=model_name,mode=mode,labels=global_labels,metrics=aggregate,fold_mean=means,fold_sd=sd,predictions=predictions,charts=charts,fit_ms=sum(f["fit_ms"] for f in results),predict_ms=sum(f["predict_ms"] for f in results),elapsed_ms=(time.perf_counter()-started)*1000,model_name=model_name, model_parameters=chosen, feature_approval_id=feature_approval.identity,pipeline_identity=approval.identity,validation_id=protocol.validation_id,feature_steps=json.loads(json.dumps(steps,allow_nan=False)),outer_test_used=False,folds=results)
