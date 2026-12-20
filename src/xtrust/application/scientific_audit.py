"""G12 read-only scientific guidance and portable, data-minimised audit receipt.

Not a training authorisation, signature or independent scientific validation.
Advice uses outer-training evidence and study design, never evaluation scores.
"""
from collections import Counter
from importlib.metadata import version, PackageNotFoundError
from functools import lru_cache
import hashlib
import json
import platform
from pathlib import Path

from xtrust.application.provenance import canonical_json
from xtrust.application.workflow import CHANNELS
from xtrust.domain.locked_protocol import LockedProtocol

SCHEMA = "xtrust-scientific-audit-v1"


def sha(value):
    # Stream the canonical representation to avoid a second full result string.
    h = hashlib.sha256()
    for fragment in json.JSONEncoder(ensure_ascii=True, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).iterencode(value):
        h.update(fragment.encode("ascii"))
    return h.hexdigest()


@lru_cache(maxsize=1)
def _runtime():
    packages = {}
    for name in ("numpy", "pandas", "scipy", "scikit-learn", "imbalanced-learn",
                 "torch", "xgboost", "lightgbm", "catboost", "PySide6"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return dict(python=platform.python_version(), os=platform.system(),
                machine=platform.machine(), packages=packages)


def runtime_identity():
    return json.loads(canonical_json(_runtime()))


def training_advice(manifest):
    """Stable bilingual rules. No validation/test counts, labels or scores."""
    m = manifest
    if m.get("fit_scope") not in ("train_only", "train_fit_and_partition_local_ordered"):
        raise ValueError("Recognised fitted training scope required")
    entries = []

    def add(code, severity, evidence, en, tr):
        entries.append(dict(code=code, severity=severity, evidence=evidence, en=en, tr=tr))

    predictors = {v["source"] for v in m["source_output_lineage"] if v["role"] == "predictor"}
    for flag in m.get("leakage_flags", []):
        if flag["column"] not in predictors:
            continue
        if flag["kind"] == "exact_target_copy":
            add("target_copy", "critical", {"feature": flag["column"]},
                "Exact target copy in training: resolve the potential leakage before modelling; do not automatically drop.",
                "Eğitimde hedefin birebir kopyası: modellemeden önce olası sızıntıyı giderin; otomatik silmeyin.")
        elif flag["kind"] == "unique_feature_review":
            add("unique_feature", "review", {"feature": flag["column"]},
                "Unique training values: verify that this is a valid predictor, not an identifier or target proxy.",
                "Tekil eğitim değerleri: kimlik veya hedef vekili değil, geçerli bir girdi olduğunu doğrulayın.")
    blanks = m.get("missing_feature_cells", {}).get("train", 0)
    nonfinite = m.get("nonfinite_feature_tokens", {}).get("train", 0)
    if blanks or nonfinite:
        add("residual_missing", "review", {"blank_cells": blanks, "nonfinite_tokens": nonfinite},
            "Review remaining training missing/nonfinite cells and estimator compatibility; imputation must fit inside folds.",
            "Kalan boş/sonlu olmayan eğitim hücrelerini ve model uyumluluğunu inceleyin; doldurma fold içinde fit edilmelidir.")
    temporal = m.get("split_mode") in ("ordered", "chronological") or bool(m.get("timestamp_column"))
    grouped = bool(m.get("group_column"))
    if m.get("retrospective_future_values"):
        add("future_values", "critical", {"retrospective_future_values": True},
            "Backward fill or interpolation can use future values. Retrospective only; not valid for forecasting.",
            "Geri doldurma veya interpolasyon gelecekteki değerleri kullanabilir. Yalnız geriye dönük analiz; tahmin için geçersiz.")
    if temporal:
        add("temporal_protocol", "review", {"split_mode": m["split_mode"], "timestamps_verified": m["timestamps_verified"]},
            "Use chronological/causal validation, check timestamp ordering and gap. Do not resample across temporal boundaries.",
            "Kronolojik/nedensel doğrulama kullanın; zaman sırası ve boşluğu kontrol edin. Zamansal sınırları aşan yeniden örnekleme yapmayın.")
    if grouped:
        add("group_protocol", "review", {"group_role": True},
            "Preserve complete group isolation in validation and avoid sample-level resampling that breaks groups.",
            "Doğrulamada grup bütünlüğünü koruyun; grupları bozan örnek düzeyinde yeniden örneklemeden kaçının.")
    if m.get("split_mode") == "stratified":
        counts = list(m.get("class_counts", {}).get("train", {}).values())
        if len(counts) > 1 and min(counts) > 0:
            ratio = max(counts) / min(counts)
            if ratio >= 3:
                add("class_imbalance", "review", {"classes": len(counts), "minority_count": min(counts), "ratio": ratio},
                    "Compare an untreated baseline and appropriate class weights using balanced accuracy, macro-F1, MCC and class recall. Resampling only on compatible training folds.",
                    "Referans ve uygun sınıf ağırlıklarını dengeli doğruluk, makro-F1, MCC ve sınıf recall ile karşılaştırın. Yeniden örnekleme yalnız uygun eğitim foldlarında.")
            if min(counts) < 6:
                add("minority_neighbors", "review", {"minority_count": min(counts)},
                    "Outer-training minority count is small; SMOTE/ADASYN neighbor feasibility must be checked separately in every fold.",
                    "Dış eğitim azınlık sınıfı küçük; SMOTE/ADASYN komşu uygunluğu her fold için ayrı kontrol edilmelidir.")
    policies = m.get("mode_report", {})
    if policies.get("scope") == "outer_train_only":
        reasons = Counter(p["reason"] for p in policies.get("suggestions", []))
        reviews = Counter(p["reason"] for p in policies.get("reviews", []))
        if reasons or reviews:
            add("preprocessing_candidates", "review", {"candidate_reasons": dict(reasons), "manual_review_reasons": dict(reviews)},
                "Review the mode-specific preprocessing candidates in the pipeline editor. Scaling depends on the estimator; categorical encodings require appropriate feature semantics.",
                "İşlem düzenleyicide moda özgü ön işleme adaylarını inceleyin. Ölçekleme modele, kategorik kodlama özellik anlamına bağlıdır.")
    outliers = m.get("outlier_policies", {}).get("smart_guided", {})
    if outliers.get("scope") == "train_only":
        flags = [x for x in outliers.get("diagnostics", []) if x.get("flagged", 0) and x["column"] in predictors]
        if flags:
            add("outlier_review", "review", {"features_with_flags": len(flags), "flagged_cells": sum(x["flagged"] for x in flags)},
                "IQR flags are not confirmed errors. Review physical meaning and validation sensitivity; no automatic row removal.",
                "IQR işaretleri doğrulanmış hata değildir. Fiziksel anlamı ve doğrulama duyarlılığını inceleyin; otomatik satır silmeyin.")
    decisions = m.get("preprocessing_mode", {}).get("decisions", [])
    if decisions:
        add("conditional_cv", "info", {"decision_count": len(decisions)},
            "The draft was selected using outer training. CV estimates are conditional on that draft; retain an independent final test.",
            "Taslak dış eğitimle seçildi. CV sonuçları bu taslağa koşulludur; bağımsız nihai test saklayın.")
    add("evaluation_boundary", "info", {"scope": "outer_train_only"},
        "Review warnings with domain expertise. Absence of flags does not prove absence of leakage or causality; never tune on the final test.",
        "Uyarıları alan uzmanlığıyla inceleyin. İşaret bulunmaması sızıntı yokluğunu veya nedenselliği kanıtlamaz; nihai testte ayar yapmayın.")
    entries.sort(key=lambda r: ({"critical": 0, "review": 1, "info": 2}[r["severity"]], r["code"]))
    return entries


def attach_artifact(run, artifact, kind):
    """Return a new receipt; no raw artifact values in the identity."""
    return {**run, "artifact_kind": kind, "artifact_sha256": sha(artifact)}


def audit_receipt(prepared, workflow, provenance, pipeline_id=None, protocol=None):
    """Snapshot current session with explicit independent vs prep-dependent links."""
    if not workflow.current("prep"):
        raise ValueError("Current fitted pipeline required")
    m = prepared.manifest
    split = LockedProtocol.from_prepared(prepared)
    prep = provenance.get("prep", {})
    source = m["source_sha256"]
    if (prep.get("source_sha256") != source or prep.get("artifact_kind") != "preprocessing_manifest"
            or prep.get("artifact_sha256") != sha(m)
            or prep.get("configuration_sha256") != sha(prep.get("configuration"))
            or m.get("role_identity") != workflow.role_identity):
        raise ValueError("Fitted pipeline provenance mismatch")
    if protocol is not None:
        if protocol.split_id != split.split_id or protocol.validation_id != workflow.protocol_identity:
            raise ValueError("Current approved validation identity mismatch")
    elif workflow.protocol_identity:
        raise ValueError("Missing approved validation snapshot")
    advice = training_advice(m)
    state = workflow.snapshot()
    ledger = []
    for channel in CHANNELS:
        run = provenance.get(channel, {})
        status = state[channel]
        row = dict(channel=channel, status=status)
        if status == "CURRENT":
            if (run.get("source_sha256") != source or run.get("configuration_sha256") != sha(run.get("configuration"))
                    or not run.get("artifact_sha256")):
                raise ValueError("Current run provenance mismatch: "+channel)
            if channel in ("model", "comparison", "validation", "science", "search") and run.get("upstream_run_id") != prep["run_id"]:
                raise ValueError("Current run upstream mismatch: "+channel)
            if channel == "analysis_preview":
                cfg = run["configuration"]
                if cfg.get("scope") != "train_only_preview" or cfg.get("split_id") != split.split_id or run.get("upstream_run_id") != prep["run_id"]:
                    raise ValueError("Current preview analysis upstream or scope mismatch")
            row.update({k:run.get(k) for k in ("run_id","created_utc","configuration_sha256","artifact_kind","artifact_sha256","upstream_run_id","runtime")})
        ledger.append(row)
    result = dict(schema=SCHEMA, scope="outer_train_only_advice", source_sha256=source,
                  role_identity=m.get("role_identity"), split_id=split.split_id,
                  partition_id_sha256={k:sha([i for i,_ in rows]) for k,rows in prepared.partitions.items()},
                  pipeline_manifest_sha256=prep["artifact_sha256"],
                  pipeline_approval_id=pipeline_id, validation_approval_id=protocol.validation_id if protocol else None,
                  mode=m.get("preprocessing_mode", {}).get("mode", "expert"),
                  draft_sha256=sha(m["pipeline_spec"]), advice=advice, advice_sha256=sha(advice),
                  ledger=ledger, limitations=["metadata_and_training_evidence_only", "not_authorization_or_signature",
                                              "no_independent_quality_claim", "historical_runs_not_included"])
    return {**result, "receipt_sha256": sha(result)}


def verify_receipt(receipt):
    if not isinstance(receipt, dict) or receipt.get("schema") != SCHEMA:
        raise ValueError("Unsupported scientific audit receipt")
    body = {k:v for k,v in receipt.items() if k != "receipt_sha256"}
    if receipt.get("receipt_sha256") != sha(body) or receipt.get("advice_sha256") != sha(receipt["advice"]):
        raise ValueError("Scientific audit digest mismatch")
    return receipt["receipt_sha256"]


def export_receipt(receipt, path):
    verify_receipt(receipt)
    path = Path(path)
    if path.suffix.lower() != ".json":
        raise ValueError("JSON extension required")
    payload = json.dumps(receipt, ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    with path.open("x", encoding="utf-8") as stream:
        try:
            stream.write(payload)
        except Exception:
            stream.close()
            path.unlink(missing_ok=True)
            raise
    return path
