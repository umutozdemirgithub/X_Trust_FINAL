import pytest
from xtrust.application.unified_catalog import unified_specs
from xtrust.science.model_catalog import models

@pytest.mark.parametrize('task',['regression','classification'])
def test_discovery_preserves_tabular_order_and_protocol(task):
    entries=unified_specs(task)
    assert [m['key'] for m in entries[:-1]] == [m['key'] for m in models(task)]
    assert entries[-1]['key']=='cnn' and entries[-1]['protocol']=='sequence'
    assert all(m['protocol']=='tabular' for m in entries[:-1])
    assert {m['key'] for m in entries if m['family']=='deep'}=={'dnn','cnn'}
    assert len({m['key'] for m in entries})==len(entries)
