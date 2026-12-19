import pytest
from test_locked_training import setup
from xtrust.science.model_training import refit_fold
from xtrust.science.fitted_pipeline import digest

@pytest.mark.parametrize('train,validation', [([0],[2]),([-1],[2]),([True],[2]),([1,1],[2]),([1],[1]),([],[2]),([1],[999999])])
def test_invalid_membership(train, validation):
    rows, prep, _, _ = setup()
    with pytest.raises(ValueError):
        refit_fold(rows, prep.manifest, dict(train_ids=train, validation_ids=validation))

def test_fold_provenance_and_isolation():
    rows, prep, plan, _ = setup()
    fold = plan['folds'][0]
    a = refit_fold(rows, prep.manifest, fold)
    changed = [r.copy() for r in rows]
    for i in set(range(1,len(rows)+1))-set(fold['train_ids']):
        changed[i-1][0] = str(100000+i)
    b = refit_fold(changed, prep.manifest, fold)
    assert a.partitions['train'] == b.partitions['train']
    assert a.fit_assets == b.fit_assets
    assert a.manifest['fold_provenance'] == b.manifest['fold_provenance']
    assert a.manifest['fold_provenance']['train_ids_sha256'] == digest(sorted(fold['train_ids']))
    assert not a.partitions['test']
