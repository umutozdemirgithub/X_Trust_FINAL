from types import SimpleNamespace
import pytest
from test_locked_training import setup
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.domain.locked_protocol import LockedProtocol


def fixture():
    _, prep, _, _ = setup()
    roles = SimpleNamespace(identity='roles', dataset_id=prep.manifest['source_sha256'])
    prep.manifest['role_identity'] = roles.identity
    registry = PipelineRegistry()
    args = (roles.dataset_id, roles.identity, LockedProtocol.from_prepared(prep).split_id, prep.manifest['pipeline_spec'])
    registry.publish(*args)
    return registry, prep, roles, args


def test_approval_and_revert():
    r,p,roles,args = fixture()
    assert r.status == 'DRAFT'
    a = r.approve(p,roles)
    assert r.require(p,roles) == a
    r.publish(*args)
    assert r.status == 'APPROVED'
    r.publish(*args[:3], [{'method':'drop','column':0}])
    r.publish(*args)
    assert r.status == 'STALE'
    with pytest.raises(ValueError): r.require(p,roles)


def test_mutated_manifest():
    r,p,roles,_ = fixture()
    r.approve(p,roles)
    p.manifest['steps'] = [] if p.manifest['steps'] else ['changed']
    with pytest.raises(ValueError): r.require(p,roles)


def test_role_mismatch_and_reset():
    r,p,roles,_ = fixture()
    r.approve(p,roles)
    roles.identity = 'other'
    with pytest.raises(ValueError): r.require(p,roles)
    r.invalidate()
    assert r.status == 'STALE'


def test_unapproved_and_partition_mutation():
    r,p,roles,_ = fixture()
    with pytest.raises(ValueError): r.require(p,roles)
    r.approve(p,roles)
    p.partitions['train'].pop()
    with pytest.raises(ValueError): r.require(p,roles)


def test_classical_ui_training_gate_static():
    import ast
    from pathlib import Path
    tree = ast.parse((Path(__file__).resolve().parents[1] / 'src/xtrust/ui/quick.py').read_text())
    # HF06-I centralizes the approved pipeline, roles and protocol checks.
    # Every tabular execution or no-fit registration route must call the same
    # gate before it creates a worker/READY record.
    def function(name):
        return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    for name in ('runModel', '_run_comparison', 'stageModelSelection'):
        fn = function(name)
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == '_selection_request' and isinstance(n.func.value, ast.Name) and n.func.value.id == 'self']
        assert len(calls) == 1
        downstream = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and ((isinstance(n.func, ast.Attribute) and n.func.attr in ('_lab_start','stage')) or (isinstance(n.func, ast.Name) and n.func.id == 'LabThread'))]
        assert downstream and all(calls[0].lineno < d.lineno for d in downstream)
    gate = function('_selection_request')
    for registry, method in [('role_registry','require_model'), ('protocol_registry','require'), ('pipeline_registry','require')]:
        calls = [n for n in ast.walk(gate) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == method and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == registry]
        assert len(calls) == 1
    assert len([n for n in ast.walk(gate) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'selection_preflight']) == 1


def test_comparison_ui_routes_share_gate():
    import ast
    from pathlib import Path
    tree = ast.parse((Path(__file__).resolve().parents[1] / 'src/xtrust/ui/quick.py').read_text())
    for name in ('runComparison', 'runFeatureComparison'):
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == '_run_comparison']
        assert len(calls) == 1
        assert isinstance(calls[0].func.value, ast.Name) and calls[0].func.value.id == 'self'
