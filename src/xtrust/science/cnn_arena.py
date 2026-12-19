"""Matched-window CPU benchmark; outer labels never enter estimator fit."""
import numpy as np
from .torch_cnn import ordered_windows
from .torch_dnn import TorchDNN
from .cnn_validation import evaluate_cnn


def evaluate_arena(x, y, *, task, length, boundaries, horizon=1, segments=None, seed=42, params=None, window_stride=1, embargo=0):
    from sklearn.linear_model import Ridge, LogisticRegression
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error
    boundaries = list(boundaries)
    folds = evaluate_cnn(x, y, task=task, length=length, boundaries=boundaries,
                         horizon=horizon, segments=segments, seed=seed, params=params, window_stride=window_stride, embargo=embargo)
    w, t, m = ordered_windows(x, y, length=length, horizon=horizon, segments=segments, window_stride=window_stride)
    flat = w.reshape(len(w), -1)
    result = []
    for f, (inner, outer, end) in zip(folds, boundaries):
        train = np.flatnonzero(m.max(axis=1) < inner)
        valid = np.flatnonzero((m.min(axis=1) >= inner+embargo) & (m.max(axis=1) < outer))
        test = np.flatnonzero((m.min(axis=1) >= outer+embargo) & (m.max(axis=1) < end))
        np.testing.assert_array_equal(m[test,-1], f['target_indices'])
        classification = task == 'classification'
        linear = LogisticRegression(max_iter=1000, random_state=seed) if classification else Ridge()
        forest = (RandomForestClassifier if classification else RandomForestRegressor)(n_estimators=50, random_state=seed, n_jobs=1)
        dnn = TorchDNN(task, seed, device='cpu', layers=1, width=16, activation='relu', optimizer='Adam', dropout=0., learning_rate=.001, l1=0., l2=0., epochs=(params or {}).get('epochs',10), batch_size=32)
        fit = np.concatenate([train,valid])
        dnn.fit(flat[fit],t[fit],split=(np.arange(len(train)),np.arange(len(train),len(fit))))
        predictions = {'cnn':f['predictions'], 'dnn':dnn.predict(flat[test])}
        for name, model in [('linear',make_pipeline(StandardScaler(),linear)),('random_forest',forest)]:
            model.fit(flat[train],t[train]); predictions[name]=model.predict(flat[test])
        metrics = {name: ({'accuracy':float(accuracy_score(t[test],p))} if classification else {'mae':float(mean_absolute_error(t[test],p)), 'rmse':float(np.sqrt(mean_squared_error(t[test],p)))}) for name,p in predictions.items()}
        result.append(dict(target_indices=m[test,-1], truth=t[test], predictions=predictions, metrics=metrics))
    return dict(manifest=dict(task=task,seed=seed,length=length,horizon=horizon,window_stride=window_stride,embargo=embargo,boundaries=boundaries,baseline='flattened identical windows',models=['cnn','dnn','linear','random_forest'],cnn_params=params or {},dnn_width=16,forest_trees=50),folds=result)
