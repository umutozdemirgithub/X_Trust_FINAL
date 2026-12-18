import pytest
from xtrust.domain.state import State, Workflow
from xtrust.infrastructure.integrity import sha256, verify


def test_gate():
    flow = Workflow(("data", "eda"))
    with pytest.raises(ValueError):
        flow.start("eda")
    flow.start("data")
    flow.finish("data", State.COMPLETE)
    assert flow.states["eda"] == State.READY
    flow.invalidate("data")
    assert flow.states["eda"] == State.STALE


def test_failure():
    flow = Workflow(("data", "eda"))
    flow.start("data")
    flow.finish("data", State.FAILED)
    assert flow.states["eda"] == State.NOT_RUN


def test_integrity(tmp_path):
    p = tmp_path / "file"
    p.write_text("original")
    entries = {"file": sha256(p)}
    verify(tmp_path, entries)
    p.write_text("changed")
    with pytest.raises(ValueError):
        verify(tmp_path, entries)


def test_escape(tmp_path):
    with pytest.raises(ValueError):
        verify(tmp_path, {"../outside": "0" * 64})
