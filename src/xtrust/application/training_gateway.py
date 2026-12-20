"""Application execution boundary for approved Training Studio jobs."""
from xtrust.application.training_studio import run_queue, run_search_handoff
from xtrust.application.workflow_audit_gate import WorkflowAuditGate


def _execute(gate, audit_context, expected, engine, args, callbacks):
    if not isinstance(gate, WorkflowAuditGate):
        raise ValueError('Scientific audit gate required')
    def require():
        approval = gate.require(*audit_context)
        if approval.receipt != expected:
            raise ValueError('Scientific audit approval changed')
        return approval
    require()
    records, prepared, workflow, roles, registry, protocols, dataset = audit_context
    role = roles.require_model(dataset, prepared.manifest, prepared.manifest.get('role_identity'))
    protocol = protocols.require(dataset, role.identity)
    result = engine(records, prepared, role, registry, protocol, *args, **callbacks)
    approval = require()
    return {**result, "scientific_audit_approval": approval.receipt}


def run_approved_queue(gate, audit_context, expected, config, **callbacks):
    return _execute(gate, audit_context, expected, run_queue, (config,), callbacks)


def run_approved_search(gate, audit_context, expected, candidates, receipt, report, handoff, **callbacks):
    return _execute(gate, audit_context, expected, run_search_handoff,
                    (candidates, audit_context[2], receipt, report, handoff), callbacks)
