"""Revision-bound scientific approval gate for the unified workflow.

Assessment is reconstructed from authoritative registries and raw records.
Acknowledging warnings never overrides blockers or missing evidence.
No scores or raw values are written to the decision. This is a session-local
approval, not a signature or proof that all forms of leakage are absent.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from xtrust.application.scientific_audit import sha, training_advice
from xtrust.domain.locked_protocol import training_plan
from xtrust.science.leakage_audit import audit_leakage
from xtrust.science.validation import key, timestamp_values

SCHEMA = "xtrust-workflow-audit-v1"


def _fold_checks(records, prepared, protocol):
    m = prepared.manifest
    plan = json.loads(protocol.validation_json)["plan"]
    cols = m["source_columns"]
    group = cols.index(m["group_column"]) if m.get("group_column") else -1
    temporal = m.get("split_mode") in ("ordered", "chronological") or bool(m.get("timestamp_column"))
    removed = set(m.get("excluded_features", [])) | {s["column"] for s in m["pipeline_spec"] if s["method"] == "drop"}
    protected = {m.get(n) for n in ("target", "timestamp_column", "group_column", "identifier_column")}
    features = [i for i,c in enumerate(cols) if i not in removed and c not in protected]
    if not features:
        raise ValueError("No raw predictors for fold audit")
    train = [i for i,_ in prepared.partitions["train"]]
    place = {i:j for j,i in enumerate(train)}
    times = None
    if temporal:
        if plan["mode"] not in ("walk", "sliding") or not m.get("timestamp_column"):
            return ["temporal_validation_protocol"]
        times = timestamp_values([records[i-1] for i in train], cols.index(m["timestamp_column"]))
        if type(plan.get("gap")) is not int or plan["gap"] < 0:
            return ["invalid_temporal_gap"]
    failures = set()
    def visit(fold):
        a, b = fold["train_ids"], fold["validation_ids"]
        for index in (features, [group] if group >= 0 else []):
            if not index:
                continue
            def keys(ids):
                return {tuple(key(records[i-1][j]) for j in index) for i in ids}
            if keys(a) & keys(b):
                failures.add("fold_group_overlap" if index == [group] else "fold_predictor_overlap")
        if times is not None:
            last, first = max(place[i] for i in a), min(place[i] for i in b)
            if last >= first or first-last-1 < plan["gap"] or times[last] >= times[first]:
                failures.add("fold_temporal_gap_or_overlap")
        for inner in fold.get("inner_folds", []):
            visit(inner)
    for fold in plan["folds"]:
        visit(fold)
    return sorted(failures)


@dataclass(frozen=True)
class AuditApproval:
    assessment_id: str
    decision_json: str

    @property
    def receipt(self):
        return json.loads(self.decision_json)


class WorkflowAuditGate:
    def __init__(self):
        self._approved = None

    def assess(self, records, prepared, workflow, roles, pipelines, protocols, dataset_id):
        if not workflow.current("prep") or prepared is None:
            raise ValueError("Current fitted pipeline required")
        role = roles.require_model(dataset_id, prepared.manifest, prepared.manifest.get("role_identity"))
        if role.identity != workflow.role_identity:
            raise ValueError("Role revision mismatch")
        pipeline = pipelines.require(prepared, role)
        protocol = protocols.require(dataset_id, role.identity)
        training_plan(protocol, prepared, "holdout", 0, 0, 0)
        leakage = audit_leakage(records, prepared, protocol)
        # Missing provenance or malformed data is an error, never a PASS.
        issues = []
        for row in leakage["issues"]:
            severity = {"critical":"BLOCKER", "review":"WARNING"}[row["severity"]]
            issues.append(dict(source="leakage", code=row["kind"], severity=severity,
                               evidence={k:v for k,v in row.items() if k not in ("kind","severity")}))
        if type(leakage.get("blocked")) is not bool or leakage["blocked"] != any(x["severity"]=="BLOCKER" for x in issues):
            raise ValueError("Inconsistent leakage audit")
        for code in _fold_checks(records, prepared, protocol):
            issues.append(dict(source="fold", code=code, severity="BLOCKER", evidence={}))
        for row in training_advice(prepared.manifest):
            severity = {"critical":"BLOCKER", "review":"WARNING", "info":"INFO"}[row["severity"]]
            issues.append(dict(source="advisor", code=row["code"], severity=severity,
                               evidence=row["evidence"], en=row["en"], tr=row["tr"]))
        issues.sort(key=lambda x: (x["severity"], x["source"], x["code"], sha(x)))
        body = dict(schema=SCHEMA, dataset_id=dataset_id, role_id=role.identity,
                    pipeline_id=pipeline.identity, pipeline_revision=pipeline.revision,
                    prep_revision=workflow.entries["prep"].revision,
                    validation_revision=workflow.entries["validation"].revision,
                    split_id=protocol.split_id, validation_id=protocol.validation_id,
                    issues=issues, blockers=sum(x["severity"]=="BLOCKER" for x in issues),
                    warnings=sum(x["severity"]=="WARNING" for x in issues),
                    limitation="Structural isolation and training indicators; not a guarantee of absence of leakage.")
        return {**body, "assessment_id":sha(body)}

    def approve(self, *context, expected_id, reason="", actor="local_operator"):
        current = self.assess(*context)
        if current["assessment_id"] != expected_id:
            raise ValueError("Scientific audit changed; refresh")
        if current["blockers"]:
            raise ValueError("Scientific audit contains non-overridable blockers")
        if not isinstance(reason,str) or len(reason)>2000 or not isinstance(actor,str) or not actor.strip() or len(actor)>200:
            raise ValueError("Invalid audit acknowledgment")
        if current["warnings"] and not reason.strip():
            raise ValueError("Warnings require explicit acknowledgment reason")
        payload = dict(schema=SCHEMA, assessment_id=expected_id,
                       reason=reason.strip(), actor=actor.strip(),
                       created_utc=datetime.now(timezone.utc).isoformat(),
                       acknowledged_warning_count=current["warnings"])
        payload["receipt_sha256"] = sha(payload)
        self._approved = AuditApproval(expected_id, json.dumps(payload,sort_keys=True,allow_nan=False))
        return self._approved

    def require(self, *context):
        current = self.assess(*context)
        if current["blockers"] or self._approved is None or self._approved.assessment_id != current["assessment_id"]:
            raise ValueError("Current scientific audit approval required")
        return self._approved
