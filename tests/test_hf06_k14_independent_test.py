import pytest
from test_hf06_j_model_search import fixture
from xtrust.application.training_studio import prepare_queue, run_queue
from xtrust.application.training_receipt import make_receipt
from xtrust.application.independent_test import evaluate_once

@pytest.mark.parametrize('task,name',[('regression','linear'),('classification','logistic')])
def test_once(tmp_path,task,name):
    f=fixture(task); c=prepare_queue(*f[1:],task,[{'name':name,'params':{}}]); r=make_receipt(run_queue(*f,c),*f[1:])
    kwargs=dict(ledger=tmp_path,require_audit=lambda: True)
    with pytest.raises(ValueError,match='confirmation'): evaluate_once(*f,r,0,**kwargs)
    assert not list(tmp_path.iterdir())
    result=evaluate_once(*f,r,0,confirmed=True,**kwargs)
    assert result['payload']['count']>0
    assert len(list(tmp_path.iterdir()))==2
    with pytest.raises(ValueError,match='already reserved'): evaluate_once(*f,r,0,confirmed=True,**kwargs)


def test_status(tmp_path):
    from xtrust.application.independent_test import holdout_status
    from xtrust.application.candidate_registry import digest
    assert holdout_status(tmp_path, '') == 'UNAVAILABLE'
    assert holdout_status(tmp_path, 'dataset') == 'AVAILABLE'
    key = digest({'dataset': 'dataset'})
    (tmp_path / (key + '.reserved.json')).touch()
    assert holdout_status(tmp_path, 'dataset') == 'RESERVED'
    (tmp_path / (key + '.result.json')).touch()
    assert holdout_status(tmp_path, 'dataset') == 'CONSUMED'
    assert holdout_status(tmp_path, 'other') == 'AVAILABLE'


def test_development_lock(tmp_path):
    from xtrust.application.independent_test import require_open_holdout
    from xtrust.application.candidate_registry import digest
    require_open_holdout(tmp_path, 'source')
    key = digest({'dataset': 'source'})
    (tmp_path / (key + '.reserved.json')).touch()
    with pytest.raises(ValueError, match='RESERVED'):
        require_open_holdout(tmp_path, 'source')
    (tmp_path / (key + '.result.json')).touch()
    with pytest.raises(ValueError, match='CONSUMED'):
        require_open_holdout(tmp_path, 'source')
    require_open_holdout(tmp_path, 'other')
    with pytest.raises(ValueError, match='UNAVAILABLE'):
        require_open_holdout(tmp_path, '')
