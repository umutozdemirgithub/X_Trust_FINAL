import pytest
from xtrust.science.multivariate_outliers import fit_novelty_detector

ROWS = [[i % 5, i // 5] for i in range(30)]

@pytest.mark.parametrize('method', ['isolation_forest', 'lof'])
def test_novelty(method):
    d = fit_novelty_detector(ROWS, method, neighbors=5)
    a = d.evaluate([[2, 2], [100, 100], ['', 1]])
    assert a[2] is None
    assert a[1]['score'] < a[0]['score']
    if method == 'lof':
        assert a[1]['outlier']
    assert a == d.evaluate([[2, 2], [100, 100], ['', 1]])
    assert a[0] == d.evaluate([[2, 2]])[0]
    assert d.n_training == 30
    with pytest.raises(ValueError):
        d.evaluate([[1]])

@pytest.mark.parametrize('kwargs', [{'contamination':0}, {'contamination':float('nan')}, {'neighbors':30}])
def test_invalid(kwargs):
    with pytest.raises(ValueError):
        fit_novelty_detector(ROWS, 'lof', **kwargs)

def test_invalid_rows():
    d = fit_novelty_detector(ROWS + [['', 2]], 'lof', neighbors=5)
    assert d.n_training == 30
    assert d.evaluate([]) == ()
    with pytest.raises(ValueError):
        fit_novelty_detector([[1,1]]*5, 'lof', neighbors=2)
