import pytest
from xtrust.science.outlier_policy import outlier_policy


def test_modes_and_roles():
    rows = [[str(i % 5), str(i), '999'] for i in range(20)] + [['1000','20','999']]
    for mode in ('automatic','smart_guided','expert'):
        result = outlier_policy(rows, ['x','z','target'], [0,1], mode)
        assert result['diagnostics'][0]['flagged'] == 1
        assert all(d['column_index'] != 2 for d in result['diagnostics'])
        assert result['approval_required'] and not result['draft_steps'] and not result['row_removal']
        assert bool(result['suggestions']) == (mode != 'expert')
        assert bool(result['multivariate_review']) == (mode != 'expert')


def test_mixed_and_degenerate():
    result = outlier_policy([['a','1'],['2','1'],['3','1'],['4','1']], ['x','z'], [0,1], 'automatic')
    assert len(result['diagnostics']) == 1
    assert result['diagnostics'][0]['status'] == 'zero_dispersion'
    assert not result['suggestions']


@pytest.mark.parametrize('eligible', [[-1],[0,0],[True]])
def test_invalid_roles(eligible):
    with pytest.raises(ValueError):
        outlier_policy([['1']], ['x'], eligible, 'automatic')
