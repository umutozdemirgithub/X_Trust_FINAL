"""G10: conservative, deterministic training-only preprocessing decisions.

Recommendations are draft operations, never fitted values or permissions.
Model-dependent transformations and destructive decisions require explicit review.
"""
from collections import Counter
import hashlib
import json
from xtrust.science.statistics import number

MODES = ("automatic", "smart_guided", "expert")
POLICY_VERSION = "xtrust-preprocessing-mode-v1"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()


def basis_identity(manifest):
    """Bind a decision to roles and split protocol, independent of fitted steps."""
    keys=("source_sha256","source_columns","target","group_column","timestamp_column",
          "identifier_column","split_mode","requested_percent","seed","deduplicate","excluded_features")
    return digest({k:manifest.get(k) for k in keys})


def mode_report(records, prepared):
    """Inspect raw outer-training members only, excluding all protected roles.

    Existing transformed features are not suggested again. The policy is
    unsupervised except for using precomputed exact-target-copy risk flags and
    reports no fitted parameters. Holdout observations never select methods.
    """
    m = prepared.manifest
    cols = m["source_columns"]
    ids = [i for i, _ in prepared.partitions["train"]]
    if not ids or len(set(ids)) != len(ids) or any(type(i) is not int or not 1 <= i <= len(records) for i in ids):
        raise ValueError("Invalid outer-training membership")
    rows = [records[i-1] for i in ids]
    if any(len(r) != len(cols) for r in rows):
        raise ValueError("Invalid source row width")
    excluded = set(m.get("excluded_features", []))
    protected = {m.get(k) for k in ("target", "group_column", "timestamp_column", "identifier_column")}
    treated = {s["column"] for s in m["pipeline_spec"]}
    target_copies = {f["column"] for f in m.get("leakage_flags", []) if f["kind"] == "exact_target_copy"}
    flags = {d["column_index"]: d for d in m.get("outlier_policies", {}).get("smart_guided", {}).get("diagnostics", [])}
    diagnostics, proposals, reviews = [], [], []
    # Bound potential expansion using the exact existing engine budgets.
    from xtrust.science.preprocessing import MAX_COLUMNS, MAX_CELLS
    remaining = min(MAX_COLUMNS, MAX_CELLS // max(1, m["eligible_rows"])) - len(prepared.columns)

    def propose(j, method, reason, automatic=False):
        step = {"column": j, "method": method}
        entry = dict(id=f"{j}:{method}", column_index=j, column=cols[j], step=step,
                     reason=reason, automatic=automatic)
        proposals.append(entry)

    def review(j, reason):
        reviews.append(dict(column=cols[j], column_index=j, reason=reason))

    for j, name in enumerate(cols):
        if name in protected or j in excluded or j in treated:
            continue
        values = [str(r[j]).strip() for r in rows]
        observed = [v for v in values if v]
        missing = len(values)-len(observed)
        numeric = sum(number(v) is not None for v in observed)
        cardinality = len(set(observed))
        kind = "empty" if not observed else "numeric" if numeric == len(observed) else "categorical" if numeric == 0 else "mixed"
        diagnostics.append(dict(column=name, column_index=j, kind=kind, missing=missing,
                                observed=len(observed), cardinality=cardinality))
        if name in target_copies:
            review(j, "target_copy"); continue
        if (not observed or missing/len(values) >= .4 or kind=="mixed"
                or any(v.casefold().lstrip("+-") in ("nan","inf","infinity") for v in observed)):
            review(j, "unsafe_or_sparse"); continue
        if kind == "numeric":
            if missing:
                if m["split_mode"] in ("ordered","chronological"):
                    review(j, "temporal_missing")
                else:
                    propose(j,"median","numeric_missing",True)
            if cardinality > 1 and not missing:
                propose(j,"standard","scale_model_dependent")
                if flags.get(j, {}).get("flagged",0):
                    propose(j,"clip_iqr","outlier_domain_review")
            if cardinality == 1:
                review(j,"constant_feature")
        else:
            # One-hot has dedicated missing and unseen channels. No arbitrary
            # ordinal mapping, target encoding, or mode replacement.
            raw_cardinality = len(set(r[j] for r in rows if str(r[j]).strip()))
            extra = raw_cardinality+1
            if 2 <= raw_cardinality <= 16 and extra <= remaining and all(len(v)<=256 for v in observed):
                propose(j,"onehot","categorical_missing_unknown",True)
                remaining -= extra
            else:
                review(j,"category_budget_or_identifier")
    automatic = [p["id"] for p in proposals if p["automatic"]][:max(0,40-len(m["pipeline_spec"]))]
    context = ["fit_train_only", "explicit_approval", "conditional_cv", "no_automatic_row_removal",
               "imbalance_model_review", "feature_selection_model_review"]
    if m["split_mode"] in ("ordered","chronological"):
        context.append("chronological_causal_only")
    if m.get("group_column"):
        context.append("group_isolation")
    result = dict(schema=POLICY_VERSION, source_sha256=m["source_sha256"],
                  training_ids_sha256=digest(ids), basis_sha256=basis_identity(m), scope="outer_train_only",
                  diagnostics=diagnostics, suggestions=proposals, reviews=reviews,
                  automatic_ids=automatic, context=context, approval_required=True,
                  cv_interpretation="conditional_on_outer_training_draft; independent outer test required")
    result["policy_sha256"] = digest(result)
    return result


def stage_mode_draft(prepared, report, mode, selected):
    """Return append-only draft and an auditable, reproducible decision receipt."""
    if mode not in MODES or mode=="expert":
        raise ValueError("Expert mode has diagnostics only")
    if not isinstance(selected,list) or any(type(v) is not str for v in selected) or len(set(selected))!=len(selected):
        raise ValueError("Invalid recommendation selection")
    if report.get("policy_sha256") != digest({k:v for k,v in report.items() if k!="policy_sha256"}):
        raise ValueError("Invalid policy identity")
    if report["source_sha256"] != prepared.manifest["source_sha256"] or report["basis_sha256"] != basis_identity(prepared.manifest) or report["training_ids_sha256"] != digest([i for i,_ in prepared.partitions["train"]]):
        raise ValueError("Stale policy source or membership")
    by_id={p["id"]:p for p in report["suggestions"]}
    if mode=="automatic":
        if selected:raise ValueError("Automatic mode accepts only the exact safe bundle")
        selected=report["automatic_ids"]
    if not selected or any(i not in by_id for i in selected):
        raise ValueError("No valid recommendation selected")
    # Individually approved Smart Guided recommendations; multiple competing
    # alternatives for one feature cannot silently be combined.
    chosen=[p for p in report["suggestions"] if p["id"] in selected]
    if len({p["column_index"] for p in chosen})!=len(chosen):
        raise ValueError("Select at most one recommendation per feature")
    old=[dict(s) for s in prepared.manifest["pipeline_spec"]]
    if len(old)+len(chosen)>40 or {s["column"] for s in old}&{p["column_index"] for p in chosen}:
        raise ValueError("Existing transformation or pipeline budget conflict")
    steps=old+[dict(p["step"]) for p in chosen]
    receipt=dict(schema=POLICY_VERSION, mode=mode, policy_sha256=report["policy_sha256"],
                 source_sha256=report["source_sha256"], training_ids_sha256=report["training_ids_sha256"],basis_sha256=report["basis_sha256"],
                 selected=[dict(id=p["id"],step=p["step"],reason=p["reason"]) for p in chosen],
                 scope="outer_train_only", draft_sha256=digest(steps), approval_required=True,
                 cv_interpretation=report["cv_interpretation"])
    return {"steps":steps,"receipt":receipt}
