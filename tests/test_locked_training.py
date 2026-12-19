import pytest
from test_model_training import load
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol, training_plan
from xtrust.science.model_training import run_experiment
from xtrust.application.comparison import compare


def setup():
    rows, prep = load('regression')
    plan = plan_validation(rows, prep, 'kfold', 3, 42)
    return rows, prep, plan, LockedProtocol.from_prepared(prep).with_validation(plan)


def test_exact_locked_membership(monkeypatch):
    rows, prep, plan, lock = setup()
    def forbidden(*args, **kwargs):
        raise AssertionError('Must not regenerate folds')
    monkeypatch.setattr('xtrust.science.model_training.plan_validation', forbidden)
    r = run_experiment(rows, prep, 'regression', 'linear', 'kfold', 3, 42, 0, 1, lock)
    assert r['validation_id'] == lock.validation_id
    assert [(f['train_ids'], f['evaluation_ids']) for f in r['folds']] == [(f['train_ids'], f['validation_ids']) for f in plan['folds']]


@pytest.mark.parametrize('mode,k,seed', [('kfold',4,42),('kfold',3,43),('group',3,42)])
def test_configuration_mismatch(mode,k,seed):
    _, prep, _, lock = setup()
    with pytest.raises(ValueError): training_plan(lock, prep, mode,k,seed,0)


def test_missing_protocol():
    _, prep, _, _ = setup()
    with pytest.raises(ValueError): training_plan(None,prep,'kfold',3,42,0)


def test_comparison_identity():
    rows, prep, _, lock = setup()
    r = compare(rows,prep,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE'],'kfold',3,42,0,protocol=lock)
    assert r['validation_id'] == lock.validation_id
    assert all(e['split_id']==lock.split_id for e in r['experiments'])
