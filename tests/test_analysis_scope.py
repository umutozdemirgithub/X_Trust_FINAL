import copy
import pytest
from test_locked_training import setup
from xtrust.application.analysis_scope import training_snapshot
from xtrust.application.dashboard import dashboard, report_text
from xtrust.application.scientific import report
from xtrust.application.workflow import Workflow


def test_holdout_mutation():
    rows,p,_,lock=setup()
    def outputs(rows):
        e,profile=training_snapshot(rows,p,lock)
        d=dashboard(e,profile,0,1)
        return d,report_text(d),report(e,profile['columns'],0,1,scope='train_only')
    before=outputs(rows)
    altered=copy.deepcopy(rows)
    for part in ('validation','test'):
        for i,_ in p.partitions[part]: altered[i-1]=['']*len(altered[i-1])
    assert outputs(altered)==before
    assert 'training partition only' in before[1]


def test_protocol_required_and_overlap():
    rows,p,_,lock=setup()
    with pytest.raises(ValueError): training_snapshot(rows,p,None)
    p.partitions['test'].append(p.partitions['train'][0])
    with pytest.raises(ValueError): training_snapshot(rows,p,lock)


def test_science_stale_on_protocol_change():
    w=Workflow(); w.update_protocol('a'); w.start('science'); w.complete('science')
    assert w.current('science')
    w.update_protocol('b'); assert not w.current('science')
