"""HF06-K14: read-only projection of the authoritative workflow registries.

The navigator does not create approvals, store duplicate revisions or grant
scientific permission. Execution gateways must still validate their contracts.
This foundation covers Data Hub to Model Selection; later stages supply the
scientific audit decision and routing policy.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class StageReadiness:
    stage: str
    status: str
    reason: str


def inspect_readiness(workflow, roles, pipelines, protocols, *, dataset_id, prepared,
                      busy=False, audit_gate=None, records=None):
    """Compute first four stage states from real, current registry evidence.

    A busy workflow never advertises an executable READY stage. A stale snapshot
    is not equivalent to a missing one. Analysis readiness means exploratory
    navigation only, not authorization to inspect an independent holdout.
    Strict import isolation and scientific audit gating are subsequent work.
    """
    if not dataset_id:
        return (StageReadiness("data_hub", "RUNNING" if busy else "NOT_RUN", "dataset_required"),
                StageReadiness("analysis", "BLOCKED", "dataset_required"),
                StageReadiness("preprocessing", "BLOCKED", "dataset_required"),
                StageReadiness("model_selection", "BLOCKED", "dataset_required"))
    role = roles.current
    if role is None or role.dataset_id != dataset_id or role.identity != workflow.role_identity:
        return (StageReadiness("data_hub", "READY" if not busy else "RUNNING", "roles_required"),
                StageReadiness("analysis", "BLOCKED", "roles_required"),
                StageReadiness("preprocessing", "BLOCKED", "roles_required"),
                StageReadiness("model_selection", "BLOCKED", "roles_required"))
    hub = StageReadiness("data_hub", "COMPLETE", "roles_current")
    analysis = StageReadiness("analysis", "READY" if not busy else "BLOCKED",
                              "exploratory_available" if not busy else "work_in_progress")
    status = workflow.status("prep")
    if status != "CURRENT" or prepared is None:
        prep = StageReadiness("preprocessing", status if status in ("RUNNING", "STALE", "FAILED", "CANCELLED")
                              else ("BLOCKED" if busy else "READY"), "current_pipeline_required")
        return hub, analysis, prep, StageReadiness("model_selection", "BLOCKED", "current_pipeline_required")
    try:
        roles.require_model(dataset_id, prepared.manifest, prepared.manifest.get("role_identity"))
        pipelines.require(prepared, role)
    except (ValueError, TypeError, KeyError, AttributeError):
        return hub, analysis, StageReadiness("preprocessing", "BLOCKED" if busy else "READY", "pipeline_approval_required"), StageReadiness("model_selection", "BLOCKED", "pipeline_approval_required")
    try:
        protocol = protocols.require(dataset_id, role.identity)
        # Reconstruct against the current split, not just a matching role ID.
        from xtrust.domain.locked_protocol import training_plan
        training_plan(protocol, prepared, "holdout", 0, 0, 0)
    except (ValueError, TypeError, KeyError, AttributeError):
        return hub, analysis, StageReadiness("preprocessing", "BLOCKED" if busy else "READY", "protocol_approval_required"), StageReadiness("model_selection", "BLOCKED", "protocol_approval_required")
    from xtrust.application.workflow_audit_gate import WorkflowAuditGate
    if not isinstance(audit_gate, WorkflowAuditGate) or records is None:
        reason = "audit_gate_pending"
    else:
        try:
            audit_gate.require(records, prepared, workflow, roles, pipelines, protocols, dataset_id)
        except (ValueError, TypeError, KeyError, AttributeError, ImportError, ArithmeticError):
            reason = "audit_approval_required"
        else:
            return (hub, analysis, StageReadiness("preprocessing", "COMPLETE", "protocol_and_audit_current"),
                    StageReadiness("model_selection", "BLOCKED" if busy else "READY",
                                   "work_in_progress" if busy else "protocol_and_audit_current"))
    return (hub, analysis, StageReadiness("preprocessing", "BLOCKED", reason),
            StageReadiness("model_selection", "BLOCKED", reason))
