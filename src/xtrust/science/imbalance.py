"""G08: training-only imbalance processing. Never changes Prepared or fold membership."""
from collections import Counter
from dataclasses import dataclass
from importlib.metadata import version
import hashlib
import inspect

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, matthews_corrcoef

from xtrust.science.fitted_pipeline import digest

METHODS = ("none", "random_over", "random_under", "smote", "smotenc", "adasyn", "class_weight")
SYNTHETIC = frozenset(("smote", "smotenc", "adasyn"))
MAX_ROWS, MAX_CELLS = 30_000, 500_000


def configuration(value=None):
    if value is None:
        value = {}
    if not isinstance(value, dict) or set(value) - {"method", "k_neighbors"}:
        raise ValueError("Invalid imbalance configuration")
    method, k = value.get("method", "none"), value.get("k_neighbors", 5)
    if method not in METHODS or type(k) not in (int, float) or not float(k).is_integer() or not 1 <= k <= 20:
        raise ValueError("Invalid imbalance method or neighbor count (1–20)")
    return {"method": method, "k_neighbors": int(k)}


def split_parameters(parameters):
    if isinstance(parameters, dict) and "imbalance" in parameters:
        return {k: v for k, v in parameters.items() if k != "imbalance"}, configuration(parameters["imbalance"])
    return parameters, configuration()


def validate_context(config, task, name, mode, manifest, model_parameters):
    method = config["method"]
    if method == "none":
        return
    if task != "classification":
        raise ValueError("Imbalance processing requires single-target classification")
    if mode == "nested" or name == "dnn":
        raise ValueError("Imbalance processing is not approved for nested or DNN training")
    if method != "class_weight" and (mode in ("group", "stratified_group", "walk", "sliding") or
            manifest.get("group_column") is not None or manifest.get("timestamp_column") is not None or
            manifest.get("split_mode") in ("group", "ordered", "chronological")):
        raise ValueError("Resampling is blocked for grouped or temporal data; consider class weights")
    if isinstance(model_parameters, dict) and model_parameters.get("class_weight") not in (None, "none"):
        raise ValueError("Do not combine imbalance processing with model-specific class weights")
    if method == "class_weight" and name == "knn":
        raise ValueError("KNN does not support class/sample weights")


def categorical_indices(features, manifest, x, method):
    """Only explicit ordinal encodings are accepted as SMOTENC categories.
    Reject one-hot, derived categorical encodings and missing-indicator interpolation.
    """
    if method not in SYNTHETIC:
        return []
    cats = []
    seen = set()
    for step in manifest.get("steps", []):
        column, kind = step["column"], step["method"]
        if kind in ("onehot", "frequency", "count", "target_encoding", "missing_indicator"):
            if column in features or any(c in features for c in step.get("output_columns", [])):
                raise ValueError("Synthetic sampling requires continuous or unscaled ordinal features; unsupported categorical/indicator encoding")
        if kind == "ordinal" and column in features:
            seen.add(column)
            cats.append(features.index(column))
        elif column in seen:
            raise ValueError("Ordinal categories may not be transformed after encoding for synthetic sampling")
    cats = sorted(set(cats))
    # Treat raw binary columns as ambiguous rather than generate fractional indicators.
    if any(len(np.unique(x[:, i])) == 2 for i in range(x.shape[1]) if i not in cats):
        raise ValueError("Binary predictors must be explicitly ordinal-encoded before synthetic sampling")
    if method == "smotenc":
        if not cats or len(cats) == x.shape[1]:
            raise ValueError("SMOTENC requires both explicit ordinal categories and continuous predictors")
    elif cats:
        raise ValueError("SMOTE/ADASYN require continuous predictors; use SMOTENC for ordinal categories")
    return cats


def counts(y):
    return dict(sorted(Counter(map(str, y)).items()))


def advice(distribution):
    if len(distribution) < 2:
        return ["At least two training classes are required."]
    nmin, nmax = min(distribution.values()), max(distribution.values())
    messages = ["Compare against an unmodified baseline using macro-F1, balanced accuracy, MCC and per-class recall; keep evaluation prevalence unchanged."]
    if nmin < nmax:
        messages.append("Class imbalance detected. Prefer class weights as a first baseline; resampling changes the training distribution, not the deployment prevalence.")
    if nmin < 6:
        messages.append("Very small minority class: default 5-neighbor synthetic sampling is infeasible; use class weights or random sampling, or carefully reduce k.")
    return messages


@dataclass
class FoldResult:
    x: np.ndarray
    y: np.ndarray
    weights: np.ndarray | None
    audit: dict


def fit_imbalance_fold(x, y, train_ids, config=None, *, seed=42, categorical=()):
    """Fit only the supplied training inputs; return separate fit arrays and audit.
    Synthetic observations never receive fabricated source record IDs.
    """
    cfg = configuration(config)
    method, k = cfg["method"], cfg["k_neighbors"]
    x, y = np.asarray(x, dtype=float), np.asarray(y)
    ids = list(train_ids)
    if (x.ndim != 2 or y.ndim != 1 or len(x) != len(y) or len(ids) != len(y)
            or len(set(ids)) != len(ids) or not x.shape[1] or not np.isfinite(x).all()
            or not 0 <= seed <= 2147483647 or type(seed) is not int):
        raise ValueError("Invalid training fold or seed")
    before = counts(y)
    if not 2 <= len(before) <= 20 or any(not str(v).strip() for v in y):
        raise ValueError("Classification requires 2–20 nonempty training classes")
    cats = list(categorical)
    if len(set(cats)) != len(cats) or any(type(i) is not int or not 0 <= i < x.shape[1] for i in cats):
        raise ValueError("Invalid categorical indices")
    if method in ("smote", "adasyn") and cats:
        raise ValueError("Continuous features required")
    if method == "smotenc" and (not cats or len(cats) == x.shape[1]):
        raise ValueError("SMOTENC requires mixed features")
    if method in SYNTHETIC:
        if any(v <= k for v in before.values() if v < max(before.values())):
            raise ValueError("Minority class requires more training rows than k_neighbors in every fold")
        if len(x) <= k:
            raise ValueError("Insufficient training rows for neighbors")
    cap = max(before.values()) * len(before)
    # ADASYN may round requested allocations upward; bound conservative worst case.
    estimate = cap + len(x) if method == "adasyn" else cap if method in ("random_over", "smote", "smotenc") else len(x)
    if estimate > MAX_ROWS or estimate*x.shape[1] > MAX_CELLS:
        raise ValueError("Resampling exceeds bounded training budget")
    weights, source_ids, lib = None, ids, None
    if method == "class_weight":
        weights = np.asarray([len(y)/(len(before)*before[str(v)]) for v in y])
    elif method != "none" and len(set(before.values())) > 1:
        from imblearn.over_sampling import RandomOverSampler, SMOTE, SMOTENC, ADASYN
        from imblearn.under_sampling import RandomUnderSampler
        lib = version("imbalanced-learn")
        options = dict(random_state=seed)
        sampler = {
            "random_over": lambda: RandomOverSampler(**options),
            "random_under": lambda: RandomUnderSampler(**options),
            "smote": lambda: SMOTE(k_neighbors=k, **options),
            "smotenc": lambda: SMOTENC(categorical_features=cats, k_neighbors=k, **options),
            "adasyn": lambda: ADASYN(n_neighbors=k, **options),
        }[method]()
        try:
            xx, yy = sampler.fit_resample(x, y)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(f"{method} infeasible in training fold: {exc}") from exc
        source_ids = [ids[i] for i in sampler.sample_indices_] if hasattr(sampler, "sample_indices_") else None
        x, y = np.asarray(xx), np.asarray(yy)
    after = counts(y)
    if set(after) != set(before) or len(y) > MAX_ROWS or x.size > MAX_CELLS or not np.isfinite(x).all():
        raise ValueError("Invalid resampling result or training budget exceeded")
    audit = {"method": method, "configuration": cfg, "seed": seed, "fit_scope": "training_only",
             "before": before, "after": after, "fit_count": len(y), "original_train_count": len(ids),
             "original_train_ids_sha256": digest(ids), "sampled_record_ids_sha256": digest(source_ids) if source_ids is not None else None,
             "synthetic_count": len(y)-len(ids) if method in SYNTHETIC else 0,
             "categorical_indices": cats, "library_version": lib,
             "class_weights": {label: len(ids)/(len(before)*count) for label,count in before.items()} if weights is not None else {},
             "fit_matrix_sha256": hashlib.sha256(np.ascontiguousarray(x, dtype="<f8").tobytes()).hexdigest(),
             "fit_labels_sha256": digest(y.tolist()), "evaluation_rows_resampled": False}
    return FoldResult(x, y, weights, audit)


def weight_kwargs(model, weights):
    if weights is None:
        return {}
    if "sample_weight" not in inspect.signature(model.fit).parameters:
        raise ValueError("Estimator does not support sample weights")
    return {"sample_weight": weights}


def imbalance_diagnostics(y, predicted, labels):
    cm = confusion_matrix(y, predicted, labels=labels)
    supports = cm.sum(axis=1)
    recall = [float(cm[i,i]/n) if n else None for i,n in enumerate(supports)]
    complete = all(v is not None for v in recall)
    return {"metrics": {"Balanced Accuracy": float(np.mean(recall)) if complete else None,
                        "G-Mean": float(np.prod(recall)**(1/len(recall))) if complete else None,
                        "MCC": float(matthews_corrcoef(y,predicted)) if complete else None,
                        "F1 (macro)": float(f1_score(y,predicted,labels=labels,average="macro",zero_division=0))},
            "per_class": [{"label": str(label), "support": int(supports[i]), "recall": recall[i]} for i,label in enumerate(labels)],
            "confusion": cm.tolist()}
