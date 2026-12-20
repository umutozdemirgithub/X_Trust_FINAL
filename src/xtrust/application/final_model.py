"""Restricted numeric final-model artifacts; no executable deserialization."""
import json
import base64
import tempfile
from pathlib import Path
import numpy as np
from scipy.special import expit, softmax
from threadpoolctl import threadpool_limits
from xtrust.application.candidate_registry import digest
from xtrust.application.training_receipt import verify_receipt
from xtrust.science.model_training import _matrix
from xtrust.science.model_catalog import build, configuration
from xtrust.science.leakage_audit import require_safe


SUPPORTED_REGRESSORS = frozenset(("linear", "ridge", "lasso", "elasticnet", "huber", "quantile"))


TREE_MODELS = {'regression': {'tree_reg', 'rf', 'extra'}, 'classification': {'tree', 'rf', 'extra'}}


def fit_final(records, prepared, roles, registry, protocol, receipt, index, *, allow_training_data=False):
    result = verify_receipt(receipt, prepared, roles, registry, protocol)
    config = result['configuration']
    if type(index) is not int or not 0 <= index < len(config['requests']):
        raise ValueError('Explicit candidate index required')
    request = config['requests'][index]
    task = config['task']
    classification = task == 'classification' and request['name'] == 'logistic'
    tree = request['name'] in TREE_MODELS.get(task, set())
    boosting = request['name'] in ('gboost', 'hist', 'ada')
    native = request['name'] in ('xgb', 'lgbm', 'cat')
    knn = request['name'] == 'knn'
    if knn and allow_training_data is not True:
        raise ValueError('KNN artifact requires explicit training data disclosure consent')
    numeric = request['name'] in ('svm', 'svr', 'gnb')
    if request['name'] not in ('mlp','dnn') and not knn and not numeric and not native and not boosting and not tree and not classification and (task != 'regression' or request['name'] not in SUPPORTED_REGRESSORS):
        raise ValueError('Final artifact requires a supported linear-family model')
    require_safe(records, prepared, protocol)
    ids, x, y, features = _matrix(prepared, 'train', task)
    params = configuration(task, request['name'], request['params'])
    classes = sorted(set(y)) if task == 'classification' else []
    with threadpool_limits(limits=1):
        model = build(task, request['name'], params, config['plan']['seed'], len(x), len(features), len(classes))
        if request['name'] == 'dnn' and params['validation_fraction'] != 0:
            raise ValueError('Final DNN requires no internal validation; explicit refit policy required')
        model.fit(x, np.asarray([classes.index(v) for v in y]) if native and classes else y)
    payload = dict(schema='xtrust-linear-final-v1', scope='outer_train_only', model=request['name'],
                   parameters=params, features=features,  receipt_sha256=receipt['sha256'],
                   pipeline_id=config['pipeline_id'], source=config['source'],
                   train_ids_sha256=digest(sorted(ids)))
    if 'scientific_audit_approval' in result:
        payload['scientific_audit_approval'] = result['scientific_audit_approval']
    if knn:
        payload.update(schema='xtrust-knn-final-v1', task=task, samples=np.asarray(x).tolist(), labels=np.asarray(y).tolist(), classes=model.classes_.tolist(), contains_training_data=True)
    elif request['name'] == 'dnn':
        payload.update(schema='xtrust-dnn-final-v1', task=task, mean=model.mean_.tolist(), scale=model.scale_.tolist(), state={k:v.detach().cpu().tolist() for k,v in model.network_.state_dict().items()})
        if classes: payload['classes']=model.classes_.tolist()
        else: payload.update(ymean=model.ymean_, yscale=model.yscale_)
    elif request['name'] == 'mlp':
        payload.update(schema='xtrust-mlp-final-v1', task=task, weights=[v.tolist() for v in model.coefs_], biases=[v.tolist() for v in model.intercepts_], activation=model.activation)
        if classes: payload['classes'] = model.classes_.tolist()
    elif numeric:
        payload.update(schema='xtrust-numeric-final-v1', task=task)
        if request['name'] == 'gnb':
            payload.update(mean=model.theta_.tolist(), variance=model.var_.tolist(), prior=model.class_prior_.tolist())
        else:
            payload.update(support=model.support_vectors_.tolist(), dual=model.dual_coef_[0].tolist(), bias=float(model.intercept_[0]), kernel=model.kernel, gamma=float(model._gamma), degree=model.degree, coef0=model.coef0)
        if classes: payload['classes'] = model.classes_.tolist()
    elif native:
        payload.update(schema='xtrust-native-final-v1', task=task, native=_encode_native(request['name'], model))
        if classes: payload['classes'] = classes
    elif request['name'] == 'hist':
        payload.update(schema='xtrust-hist-final-v1', task=task,
                       initial=model._baseline_prediction.ravel().tolist(),
                       stages=[[_encode_hist(m.nodes) for m in stage] for stage in model._predictors])
        if task == 'classification': payload['classes'] = model.classes_.tolist()
    elif request['name'] == 'ada':
        payload.update(schema='xtrust-ada-final-v1', task=task,
                       weights=model.estimator_weights_[:len(model.estimators_)].tolist(),
                       trees=[_encode_tree(m.tree_) for m in model.estimators_])
        if task == 'classification': payload['classes'] = model.classes_.tolist()
    elif boosting:
        initial = model._raw_predict_init(x)
        if not np.all(initial == initial[0]):
            raise ValueError("Unsupported nonconstant boosting initializer")
        payload.update(schema="xtrust-gboost-final-v1", task=task, initial=initial[0].tolist(), rate=float(model.learning_rate), stages=[[_encode_tree(m.tree_) for m in stage] for stage in model.estimators_])
        if task == "classification":
            payload["classes"] = model.classes_.tolist()
    elif tree:
        payload.update(schema='xtrust-tree-final-v1', task=task, trees=[_encode_tree(m.tree_) for m in getattr(model, 'estimators_', [model])])
        if task == 'classification':
            payload['classes'] = model.classes_.tolist()
    else:
        payload.update(coefficients=model.coef_.tolist(), intercept=model.intercept_.tolist() if classification else float(model.intercept_))
    if classification:
        payload.update(schema='xtrust-logistic-final-v1', classes=model.classes_.tolist())
    artifact = dict(payload=payload, sha256=digest(payload))
    predict_transformed(artifact, x, features, config['pipeline_id'])
    return artifact


def predict_transformed(artifact, x, features, pipeline_id):
    p = artifact['payload']
    if p.get('schema') == 'xtrust-dnn-final-v1':
        values = _dnn_predict(artifact,x,features,pipeline_id)
        return np.asarray(p['classes'])[values.argmax(axis=1)] if p['task']=='classification' else values[:,0]
    if p.get('schema') == 'xtrust-knn-final-v1':
        return np.asarray(p['classes'])[np.argmax(_knn_predict(artifact, x, features, pipeline_id), axis=1)]
    if p.get('schema') == 'xtrust-mlp-final-v1':
        values = _mlp_predict(artifact, x, features, pipeline_id)
        return np.asarray(p['classes'])[np.argmax(values, axis=1)] if p['task'] == 'classification' else values[:, 0]
    if p.get('schema') == 'xtrust-numeric-final-v1':
        values = _numeric_predict(artifact, x, features, pipeline_id)
        if p['model'] == 'svm': return np.asarray(p['classes'])[(values >= 0).astype(int)]
        if p['model'] == 'gnb': return np.asarray(p['classes'])[np.argmax(values, axis=1)]
        return values
    if p.get('schema') == 'xtrust-native-final-v1':
        values = _native_predict(artifact, x, features, pipeline_id)
        return np.asarray(p['classes'])[np.argmax(values, axis=1)] if p['task'] == 'classification' else values
    if p.get('schema') in ('xtrust-hist-final-v1', 'xtrust-ada-final-v1'):
        values = _extra_boost(artifact, x, features, pipeline_id)
        return np.asarray(p['classes'])[np.argmax(values, axis=1)] if p['task'] == 'classification' else values[:, 0]
    if p.get('schema') == 'xtrust-gboost-final-v1':
        scores = _boost_scores(artifact, x, features, pipeline_id)
        if p['task'] == 'regression':
            return scores[:, 0]
        return np.asarray(p['classes'])[np.argmax(_boost_prob(scores), axis=1)]
    if p.get('schema') == 'xtrust-tree-final-v1':
        values = _tree_predict(artifact, x, features, pipeline_id)
        return np.asarray(p['classes'])[np.argmax(values, axis=1)] if p['task'] == 'classification' else values[:, 0]
    if p.get('schema') == 'xtrust-logistic-final-v1':
        probabilities = predict_proba_transformed(artifact, x, features, pipeline_id)
        return np.asarray(p['classes'])[np.argmax(probabilities, axis=1)]
    if artifact['sha256'] != digest(p) or p['schema'] != 'xtrust-linear-final-v1' or p['scope'] != 'outer_train_only' or p['model'] not in SUPPORTED_REGRESSORS:
        raise ValueError('Invalid final artifact')
    if features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Pipeline or feature mismatch')
    x = np.asarray(x, dtype=float)
    coef = np.asarray(p['coefficients'], dtype=float)
    intercept = float(p['intercept'])
    if x.ndim != 2 or coef.shape != (len(features),) or x.shape[1] != len(features) or not np.isfinite(x).all() or not np.isfinite(coef).all() or not np.isfinite(intercept):
        raise ValueError('Invalid numeric model or input')
    prediction = x @ coef + intercept
    if not np.isfinite(prediction).all():
        raise ValueError('Nonfinite prediction')
    return prediction


def export_final(path, artifact, *, allow_sensitive=False):
    p = artifact['payload']
    predict_transformed(artifact, np.empty((0, len(p['features']))), p['features'], p['pipeline_id'])
    if (p.get('contains_training_data') or p.get('model') in ('knn', 'svm', 'svr')) and allow_sensitive is not True:
        raise ValueError('Explicit sensitive artifact export consent required')
    _write_artifact(path, artifact)


def load_final(path):
    artifact = _read_artifact(path)
    p = artifact['payload']
    predict_transformed(artifact, np.empty((0, len(p['features']))), p['features'], p['pipeline_id'])
    return artifact


def predict_proba_transformed(artifact, x, features, pipeline_id):
    p = artifact['payload']
    if p.get('schema') == 'xtrust-dnn-final-v1' and p.get('task')=='classification':
        return _dnn_predict(artifact,x,features,pipeline_id)
    if p.get('schema') == 'xtrust-knn-final-v1':
        return _knn_predict(artifact, x, features, pipeline_id)
    if p.get('schema') == 'xtrust-mlp-final-v1' and p.get('task') == 'classification':
        return _mlp_predict(artifact, x, features, pipeline_id)
    if p.get('schema') == 'xtrust-numeric-final-v1' and p.get('model') == 'gnb':
        return _numeric_predict(artifact, x, features, pipeline_id)
    if p.get('schema') == 'xtrust-native-final-v1' and p.get('task') == 'classification':
        return _native_predict(artifact, x, features, pipeline_id)
    if p.get('schema') in ('xtrust-hist-final-v1', 'xtrust-ada-final-v1') and p.get('task') == 'classification':
        return _extra_boost(artifact, x, features, pipeline_id)
    if p.get('schema') == 'xtrust-gboost-final-v1' and p.get('task') == 'classification':
        return _boost_prob(_boost_scores(artifact, x, features, pipeline_id))
    if p.get('schema') == 'xtrust-tree-final-v1' and p.get('task') == 'classification':
        return _tree_predict(artifact, x, features, pipeline_id)
    if artifact['sha256'] != digest(p) or p['schema'] != 'xtrust-logistic-final-v1' or p['scope'] != 'outer_train_only' or p['model'] != 'logistic':
        raise ValueError('Invalid logistic artifact')
    if features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Pipeline or feature mismatch')
    classes = p['classes']
    if not isinstance(classes, list) or len(classes) < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != len(classes):
        raise ValueError('Invalid class labels')
    x, coef, intercept = (np.asarray(v, dtype=float) for v in (x, p['coefficients'], p['intercept']))
    n = 1 if len(classes) == 2 else len(classes)
    if x.ndim != 2 or x.shape[1] != len(features) or coef.shape != (n, len(features)) or intercept.shape != (n,) or not all(np.isfinite(v).all() for v in (x, coef, intercept)):
        raise ValueError('Invalid numeric model or input')
    scores = x @ coef.T + intercept
    if not np.isfinite(scores).all():
        raise ValueError('Nonfinite scores')
    if n == 1:
        prob = expit(scores[:, 0])
        return np.column_stack((1 - prob, prob))
    return softmax(scores, axis=1)


def _encode_tree(t):
    return dict(left=t.children_left.tolist(), right=t.children_right.tolist(),
                feature=t.feature.tolist(), threshold=t.threshold.tolist(),
                value=t.value[:, 0, :].tolist())


def _tree_predict(artifact, x, features, pipeline_id, *, dtype=np.float32):
    p = artifact['payload']
    task = p.get('task')
    if (artifact['sha256'] != digest(p) or p.get('scope') != 'outer_train_only'
            or p.get('model') not in TREE_MODELS.get(task, set())
            or features != p['features'] or pipeline_id != p['pipeline_id']):
        raise ValueError('Invalid tree artifact or context')
    x = np.asarray(x, dtype=dtype)
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all():
        raise ValueError('Invalid tree input')
    classes = p.get('classes', [])
    if task == 'classification' and (len(classes) < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != len(classes)):
        raise ValueError('Invalid classes')
    width = len(classes) if task == 'classification' else 1
    trees = p['trees']
    if not 1 <= len(trees) <= 1000 or (p['model'] in ('tree', 'tree_reg') and len(trees) != 1):
        raise ValueError('Invalid tree count')
    out = np.zeros((len(x), width))
    for t in trees:
        left, right, feature = (np.asarray(t[k]) for k in ('left', 'right', 'feature'))
        threshold, value = (np.asarray(t[k], dtype=float) for k in ('threshold', 'value'))
        n = len(left)
        if not 1 <= n <= 1000000 or any(a.shape != (n,) or a.dtype.kind not in 'iu' for a in (left, right, feature)) or threshold.shape != (n,) or value.shape != (n, width) or not np.isfinite(threshold).all() or not np.isfinite(value).all():
            raise ValueError('Invalid tree arrays')
        leaf = left == -1
        idx = np.arange(n)
        if np.any(right[leaf] != -1) or np.any(left[~leaf] <= idx[~leaf]) or np.any(right[~leaf] <= idx[~leaf]) or np.any(left[~leaf] >= n) or np.any(right[~leaf] >= n) or np.any(feature[~leaf] < 0) or np.any(feature[~leaf] >= len(features)):
            raise ValueError('Invalid tree topology')
        children = np.concatenate((left[~leaf], right[~leaf]))
        if not np.array_equal(np.sort(children), np.arange(1, n)):
            raise ValueError('Invalid tree parentage')
        if task == 'classification':
            sums = value.sum(axis=1)
            if np.any(value < 0) or np.any(sums[leaf] <= 0):
                raise ValueError('Invalid class weights')
            value[leaf] /= sums[leaf, None]
        nodes = np.zeros(len(x), dtype=int)
        while np.any(~leaf[nodes]):
            rows = np.flatnonzero(~leaf[nodes]); current = nodes[rows]
            nodes[rows] = np.where(x[rows, feature[current]] <= threshold[current], left[current], right[current])
        out += value[nodes] / len(trees)
    if not np.isfinite(out).all():
        raise ValueError('Nonfinite tree prediction')
    return out


def _boost_prob(scores):
    if scores.shape[1] == 1:
        prob = expit(scores[:, 0])
        return np.column_stack((1 - prob, prob))
    return softmax(scores, axis=1)


def _boost_scores(artifact, x, features, pipeline_id):
    p = artifact['payload']
    if artifact['sha256'] != digest(p) or p.get('scope') != 'outer_train_only' or p.get('model') != 'gboost' or p.get('task') not in ('regression', 'classification') or features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Invalid boosting artifact')
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all():
        raise ValueError('Invalid boosting input')
    classes = p.get('classes', [])
    if p['task'] == 'classification' and (len(classes) < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != len(classes)):
        raise ValueError('Invalid boosting classes')
    width = len(classes) if len(classes) > 2 else 1
    initial = np.asarray(p['initial'], dtype=float)
    rate = float(p['rate'])
    if initial.shape != (width,) or not np.isfinite(initial).all() or not np.isfinite(rate) or rate <= 0 or not 1 <= len(p['stages']) <= 1000:
        raise ValueError('Invalid boosting parameters')
    scores = np.tile(initial, (len(x), 1))
    for stage in p['stages']:
        if len(stage) != width:
            raise ValueError('Invalid boosting stage')
        for j, tree in enumerate(stage):
            q = dict(scope='outer_train_only', model='tree_reg', task='regression', features=features, pipeline_id=pipeline_id, trees=[tree])
            scores[:, j] += rate * _tree_predict(dict(payload=q, sha256=digest(q)), x, features, pipeline_id)[:, 0]
    if not np.isfinite(scores).all():
        raise ValueError('Nonfinite boosting scores')
    return scores


def _encode_hist(nodes):
    if np.any(nodes['is_categorical']):
        raise ValueError('Categorical histogram nodes unsupported')
    leaf = nodes['is_leaf'].astype(bool)
    return dict(left=np.where(leaf, -1, nodes['left'].astype(np.int64)).tolist(),
                right=np.where(leaf, -1, nodes['right'].astype(np.int64)).tolist(),
                feature=nodes['feature_idx'].tolist(), threshold=nodes['num_threshold'].tolist(),
                value=nodes['value'][:, None].tolist())


def _extra_boost(artifact, x, features, pipeline_id):
    p = artifact['payload']; task = p.get('task'); name = p.get('model')
    if (artifact['sha256'] != digest(p) or p.get('scope') != 'outer_train_only'
        or name not in ('hist', 'ada') or p['schema'] != f'xtrust-{name}-final-v1'
        or task not in ('regression', 'classification') or features != p['features'] or pipeline_id != p['pipeline_id']):
        raise ValueError('Invalid ensemble artifact')
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all():
        raise ValueError('Invalid ensemble input')
    classes = p.get('classes', []); k = len(classes)
    if task == 'classification' and (k < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != k):
        raise ValueError('Invalid classes')
    def tree_values(tree, classification=False):
        q = dict(scope='outer_train_only', model='tree' if classification else 'tree_reg', task='classification' if classification else 'regression', features=features, pipeline_id=pipeline_id, trees=[tree])
        if classification: q['classes'] = classes
        return _tree_predict(dict(payload=q, sha256=digest(q)), x, features, pipeline_id, dtype=float if name == 'hist' else np.float32)
    if name == 'hist':
        width = k if k > 2 else 1
        initial = np.asarray(p['initial'], dtype=float)
        if initial.shape != (width,) or not np.isfinite(initial).all() or not 1 <= len(p['stages']) <= 1000:
            raise ValueError('Invalid histogram stages')
        scores = np.tile(initial, (len(x), 1))
        for stage in p['stages']:
            if len(stage) != width: raise ValueError('Invalid histogram stage width')
            for j, tree in enumerate(stage): scores[:, j] += tree_values(tree)[:, 0]
        out = _boost_prob(scores) if task == 'classification' else scores
    else:
        weights = np.asarray(p['weights'], dtype=float); trees = p['trees']
        if not 1 <= len(trees) <= 1000 or weights.shape != (len(trees),) or not np.isfinite(weights).all() or np.any(weights < 0) or not np.isfinite(weights.sum()) or weights.sum() <= 0:
            raise ValueError('Invalid AdaBoost weights')
        if task == 'classification':
            scores = np.zeros((len(x), k))
            for tree, w in zip(trees, weights):
                labels = np.argmax(tree_values(tree, True), axis=1)
                scores += np.where(labels[:, None] == np.arange(k), w, -w / (k-1))
            scores /= weights.sum()
            out = softmax(scores if k == 2 else scores / (k-1), axis=1)
        else:
            values = np.column_stack([tree_values(t)[:, 0] for t in trees])
            order = np.argsort(values, axis=1)
            idx = np.argmax(np.cumsum(weights[order], axis=1) >= weights.sum()/2, axis=1)
            out = values[np.arange(len(x)), order[np.arange(len(x)), idx]][:, None]
    if not np.isfinite(out).all(): raise ValueError('Nonfinite ensemble prediction')
    return out


def _encode_native(name, model):
    if name == 'xgb':
        return model.get_booster().save_raw(raw_format='json').decode('utf-8')
    if name == 'lgbm':
        return model.booster_.model_to_string()
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'model.cbm'
        model.save_model(str(path), format='cbm')
        return base64.b64encode(path.read_bytes()).decode('ascii')


def _native_predict(artifact, x, features, pipeline_id):
    p = artifact['payload']; name = p.get('model'); task = p.get('task')
    if (artifact['sha256'] != digest(p) or p.get('scope') != 'outer_train_only'
        or name not in ('xgb', 'lgbm', 'cat') or task not in ('regression', 'classification')
        or features != p['features'] or pipeline_id != p['pipeline_id']):
        raise ValueError('Invalid native artifact or context')
    x = np.asarray(x, dtype=float); classes = p.get('classes', [])
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all():
        raise ValueError('Invalid native input')
    if task == 'classification' and (len(classes) < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != len(classes)):
        raise ValueError('Invalid classes')
    raw = p['native']
    if not isinstance(raw, str) or not 0 < len(raw) <= 64 * 1024 * 1024:
        raise ValueError('Invalid native model size')
    with threadpool_limits(limits=1):
        if name == 'xgb':
            import xgboost as lib
            model = lib.Booster(params={'nthread': 1}); model.load_model(bytearray(raw.encode('utf-8')))
            if model.num_features() != len(features): raise ValueError('Native feature mismatch')
            out = model.predict(lib.DMatrix(x, nthread=1)) if len(x) else None
        elif name == 'lgbm':
            import lightgbm as lib
            model = lib.Booster(model_str=raw)
            if model.num_feature() != len(features): raise ValueError('Native feature mismatch')
            out = model.predict(x, num_threads=1) if len(x) else None
        else:
            from catboost import CatBoostClassifier, CatBoostRegressor
            model = CatBoostClassifier() if task == 'classification' else CatBoostRegressor()
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'model.cbm'; path.write_bytes(base64.b64decode(raw, validate=True))
                model.load_model(str(path), format='cbm')
            if len(model.feature_names_) != len(features): raise ValueError('Native feature mismatch')
            out = (model.predict_proba(x, thread_count=1) if task == 'classification' else model.predict(x, thread_count=1)) if len(x) else None
    if out is None: return np.empty((0, len(classes))) if task == 'classification' else np.empty(0)
    out = np.asarray(out, dtype=float)
    if task == 'classification' and out.ndim == 1 and len(classes) == 2: out = np.column_stack((1-out, out))
    expected = (len(x), len(classes)) if task == 'classification' else (len(x),)
    if out.shape != expected or not np.isfinite(out).all(): raise ValueError('Invalid native prediction')
    if task == 'classification' and (np.any(out < 0) or np.any(out > 1) or not np.allclose(out.sum(axis=1), 1, atol=1e-6)):
        raise ValueError('Invalid native probabilities')
    return out


def _numeric_predict(artifact, x, features, pipeline_id):
    p = artifact['payload']; name = p['model']
    if artifact['sha256'] != digest(p) or p['scope'] != 'outer_train_only' or features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Invalid numeric artifact context')
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all(): raise ValueError('Invalid input')
    classes = p.get('classes', [])
    if name in ('svm','gnb') and (p['task'] != 'classification' or len(classes) < 2 or not all(isinstance(c,str) for c in classes) or len(set(classes)) != len(classes)): raise ValueError('Invalid classes')
    if name == 'gnb':
        mean, var, prior = (np.asarray(p[k], dtype=float) for k in ('mean','variance','prior'))
        if mean.shape != (len(classes),len(features)) or var.shape != mean.shape or prior.shape != (len(classes),) or not all(np.isfinite(a).all() for a in (mean,var,prior)) or np.any(var <= 0) or np.any(prior <= 0) or not np.isclose(prior.sum(),1): raise ValueError('Invalid Gaussian parameters')
        scores = np.column_stack([np.log(w)-.5*np.sum(np.log(2*np.pi*v)+(x-m)**2/v,axis=1) for m,v,w in zip(mean,var,prior)])
        out = softmax(scores,axis=1)
    elif name in ('svm','svr'):
        if (name == 'svm' and len(classes) != 2) or (name == 'svr' and p['task'] != 'regression'): raise ValueError('Unsupported SVM task')
        sv, dual = (np.asarray(p[k],dtype=float) for k in ('support','dual'))
        gamma,bias,coef0 = (float(p[k]) for k in ('gamma','bias','coef0'))
        degree=p['degree']; kernel=p['kernel']
        if sv.ndim != 2 or sv.shape[1] != len(features) or len(sv)>8000 or dual.shape != (len(sv),) or not all(np.isfinite(a).all() for a in (sv,dual,[gamma,bias,coef0])) or gamma<=0 or type(degree) is not int or not 0<=degree<=20 or kernel not in ('linear','rbf','poly','sigmoid'): raise ValueError('Invalid kernel parameters')
        out=np.empty(len(x))
        for i in range(0,len(x),128):
            z=x[i:i+128]; dot=z@sv.T
            if kernel=='rbf': dot=np.exp(-gamma*np.maximum(0,(z*z).sum(1)[:,None]+(sv*sv).sum(1)-2*dot))
            elif kernel=='poly': dot=(gamma*dot+coef0)**degree
            elif kernel=='sigmoid': dot=np.tanh(gamma*dot+coef0)
            out[i:i+128]=dot@dual+bias
    else: raise ValueError('Unsupported numeric model')
    if not np.isfinite(out).all(): raise ValueError('Nonfinite prediction')
    return out


def _mlp_predict(artifact, x, features, pipeline_id):
    p = artifact['payload']
    if artifact['sha256'] != digest(p) or p['scope'] != 'outer_train_only' or p['model'] != 'mlp' or features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Invalid MLP context')
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(features) or not np.isfinite(x).all():
        raise ValueError('Invalid MLP input')
    activation = {'relu': lambda v: np.maximum(v, 0), 'tanh': np.tanh, 'logistic': expit}.get(p['activation'])
    if activation is None or not 2 <= len(p['weights']) <= 5 or len(p['weights']) != len(p['biases']):
        raise ValueError('Invalid MLP architecture')
    classes = p.get('classes', [])
    if p['task'] == 'classification':
        if len(classes) < 2 or not all(isinstance(c, str) for c in classes) or len(set(classes)) != len(classes):
            raise ValueError('Invalid MLP classes')
        outputs = 1 if len(classes) == 2 else len(classes)
    elif p['task'] == 'regression': outputs = 1
    else: raise ValueError('Invalid MLP task')
    for i, (w, b) in enumerate(zip(p['weights'], p['biases'])):
        w, b = np.asarray(w, dtype=float), np.asarray(b, dtype=float)
        last = i == len(p['weights']) - 1
        if w.ndim != 2 or w.shape[0] != x.shape[1] or b.shape != (w.shape[1],) or (w.shape[1] != outputs if last else not 1 <= w.shape[1] <= 128) or not np.isfinite(w).all() or not np.isfinite(b).all():
            raise ValueError('Invalid MLP layer')
        x = x @ w + b
        if not np.isfinite(x).all(): raise ValueError('Nonfinite MLP output')
        if not last: x = activation(x)
    if classes:
        if outputs == 1:
            q = expit(x[:, 0]); return np.column_stack((1-q, q))
        return softmax(x, axis=1)
    return x


def _knn_predict(artifact, x, features, pipeline_id):
    p = artifact['payload']
    if artifact['sha256'] != digest(p) or p['scope'] != 'outer_train_only' or p['model'] != 'knn' or p['task'] != 'classification' or p.get('contains_training_data') is not True or features != p['features'] or pipeline_id != p['pipeline_id']:
        raise ValueError('Invalid KNN context')
    samples = np.asarray(p['samples'], dtype=float)
    x = np.asarray(x, dtype=float)
    labels = p['labels']
    classes = p['classes']
    if samples.ndim != 2 or x.ndim != 2 or samples.shape[1] != len(features) or x.shape[1] != len(features) or samples.size > 2_000_000 or not np.isfinite(samples).all() or not np.isfinite(x).all():
        raise ValueError('Invalid KNN matrix')
    if len(labels) != len(samples) or not all(isinstance(v, str) for v in labels) or sorted(set(labels)) != classes or len(classes) < 2:
        raise ValueError('Invalid KNN labels')
    params = configuration('classification', 'knn', p['parameters'])
    model = build('classification', 'knn', params, 42, len(samples), len(features))
    model.fit(samples, labels)
    if not len(x): return np.empty((0, len(classes)))
    if len(x)*samples.size > 30_000_000: raise ValueError('KNN inference budget exceeded')
    return model.predict_proba(x)


def _dnn_predict(artifact,x,features,pipeline_id):
    import torch
    from torch import nn
    p=artifact['payload']
    if artifact['sha256']!=digest(p) or p['scope']!='outer_train_only' or p['model']!='dnn' or features!=p['features'] or pipeline_id!=p['pipeline_id']:
        raise ValueError('Invalid DNN context')
    task=p['task']; params=configuration(task,'dnn',p['parameters'])
    classes=p.get('classes',[])
    if task=='classification':
        if len(classes)<2 or not all(isinstance(c,str) for c in classes) or len(set(classes))!=len(classes): raise ValueError('Invalid DNN classes')
        outputs=len(classes)
    elif task=='regression': outputs=1
    else: raise ValueError('Invalid DNN task')
    x=np.asarray(x,dtype=np.float32); mean=np.asarray(p['mean'],dtype=np.float32); scale=np.asarray(p['scale'],dtype=np.float32)
    if x.ndim!=2 or x.shape[1]!=len(features) or mean.shape!=(len(features),) or scale.shape!=mean.shape or not all(np.isfinite(v).all() for v in (x,mean,scale)) or np.any(scale<=0): raise ValueError('Invalid DNN input')
    dims=[len(features),*[params[f'width_{i}'] or params['width'] for i in range(1,params['layers']+1)],outputs]
    work=sum(a*b for a,b in zip(dims,dims[1:]))
    if work>2_000_000 or len(x)*work>500_000_000: raise ValueError('DNN inference budget exceeded')
    activation={'relu':nn.ReLU,'gelu':nn.GELU,'tanh':nn.Tanh,'silu':nn.SiLU,'leaky_relu':nn.LeakyReLU}[params['activation']]
    with torch.random.fork_rng(devices=[]):
        modules=[]
        for a,b in zip(dims[:-2],dims[1:-1]):
            modules.append(nn.Linear(a,b))
            if params['batch_norm']=='on': modules.append(nn.BatchNorm1d(b))
            modules.extend([activation(),nn.Dropout(params['dropout'])])
        modules.append(nn.Linear(dims[-2],outputs)); net=nn.Sequential(*modules)
    expected=net.state_dict()
    if set(expected)!=set(p['state']): raise ValueError('Invalid DNN state keys')
    state={}
    for k,v in expected.items():
        a=torch.as_tensor(p['state'][k],dtype=v.dtype)
        if a.shape!=v.shape or not torch.isfinite(a).all() or (k.endswith('running_var') and (a<0).any()): raise ValueError('Invalid DNN state tensor')
        state[k]=a
    net.load_state_dict(state); net.eval()
    with torch.no_grad():
        out=net(torch.tensor((x-mean)/scale))
        if task=='classification': out=out.softmax(dim=1)
        else:
            ym,ys=float(p['ymean']),float(p['yscale'])
            if not np.isfinite([ym,ys]).all() or ys<=0: raise ValueError('Invalid DNN target scaling')
            out=out*ys+ym
        result=out.numpy()
    if not np.isfinite(result).all(): raise ValueError('Nonfinite DNN output')
    return result


def bind_replay(artifact, prepared, roles, registry):
    """Bind a stateless fitted pipeline to an artifact under current approval."""
    from copy import deepcopy
    from xtrust.science.fitted_pipeline import from_prepared
    p = artifact['payload']
    approval = registry.require(prepared, roles)
    if artifact['sha256'] != digest(p) or p['pipeline_id'] != approval.identity or p['source'] != roles.dataset_id:
        raise ValueError('Model and approved pipeline mismatch')
    fitted = from_prepared(prepared)
    payload = dict(schema='xtrust-inference-bundle-v1', model=deepcopy(artifact), fitted=fitted)
    return dict(payload=payload, sha256=digest(payload))


def predict_raw(bundle, columns, records, *, probabilities=False):
    """Replay frozen transforms without fitting or consuming target values."""
    from xtrust.science.fitted_pipeline import transform, verified
    from xtrust.science.statistics import number
    p = bundle['payload']
    if bundle['sha256'] != digest(p) or p['schema'] != 'xtrust-inference-bundle-v1':
        raise ValueError('Invalid inference bundle')
    artifact = p['model']; model = artifact['payload']; fitted = verified(p['fitted'])
    if fitted['source_sha256'] != model['source'] or fitted['target'] in columns:
        raise ValueError('Inference requires matching source provenance and target-free input')
    out, rows = transform(p['fitted'], columns, records)
    features = model['features']
    if [c for c in out if c in features] != features:
        raise ValueError('Replay feature schema mismatch')
    indices = [out.index(c) for c in features]
    x = [[number(row[i]) for i in indices] for row in rows]
    if any(v is None for row in x for v in row):
        raise ValueError('Missing or nonnumeric inference predictor')
    fn = predict_proba_transformed if probabilities else predict_transformed
    return fn(artifact, np.asarray(x, dtype=float), features, model['pipeline_id'])


MAX_BUNDLE_BYTES = 128 * 1024 * 1024


def verify_bundle(bundle):
    from xtrust.science.fitted_pipeline import verified
    if not isinstance(bundle, dict) or set(bundle) != {'payload', 'sha256'}:
        raise ValueError('Invalid bundle envelope')
    p = bundle['payload']
    if not isinstance(p, dict) or set(p) != {'schema', 'model', 'fitted'} or p['schema'] != 'xtrust-inference-bundle-v1' or digest(p) != bundle['sha256']:
        raise ValueError('Invalid bundle checksum or schema')
    artifact = p['model']
    model = artifact['payload']
    fitted = verified(p['fitted'])
    features = model['features']
    if fitted['source_sha256'] != model['source'] or fitted['target'] in features or [c for c in fitted['output_columns'] if c in features] != features:
        raise ValueError('Bundle provenance or feature mismatch')
    predict_transformed(artifact, np.empty((0, len(features))), features, model['pipeline_id'])
    return bundle


def export_bundle(path, bundle, *, allow_sensitive=False):
    verify_bundle(bundle)
    p = bundle['payload']
    if (p['model']['payload'].get('contains_training_data') or p['model']['payload'].get('model') in ('knn', 'svm', 'svr') or any(s['method'] in {'knn', 'iterative', 'target_encoding', 'frequency', 'count'} for s in p['fitted']['payload']['steps'])) and allow_sensitive is not True:
        raise ValueError('Explicit sensitive artifact export consent required')
    _write_artifact(path, bundle)


def _write_artifact(path, bundle):
    data = json.dumps(bundle, allow_nan=False, sort_keys=True).encode('utf-8')
    if len(data) > MAX_BUNDLE_BYTES:
        raise ValueError('Bundle size limit exceeded')
    with Path(path).open('xb') as stream:
        stream.write(data)


def _read_artifact(path):
    with Path(path).open('rb') as stream:
        data = stream.read(MAX_BUNDLE_BYTES + 1)
    if len(data) > MAX_BUNDLE_BYTES:
        raise ValueError('Bundle size limit exceeded')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON constant')
    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=unique, parse_constant=invalid)
    except RecursionError as exc:
        raise ValueError('Artifact nesting limit exceeded') from exc


def load_bundle(path):
    return verify_bundle(_read_artifact(path))
