import pytest
from xtrust.science.encoding_advisor import encoding_advisor, comparison_histogram

@pytest.mark.parametrize('mode', ['automatic','smart_guided','expert'])
def test_modes_and_roles(mode):
    result=encoding_advisor([[1,'a',99],[2,'b',100]], ['x','c','target'], [0,1], mode)
    assert [d['column_index'] for d in result['diagnostics']]==[0,1]
    assert result['approval_required'] and not result['draft_steps']
    assert len(result['suggestions'])==(0 if mode=='expert' else 2)

def test_cardinality():
    r=encoding_advisor([[f'c{i}'] for i in range(40)], ['c'], [0], 'automatic')
    assert r['suggestions'][0]['method']=='frequency'

def test_constant_and_missing():
    r=encoding_advisor([[1,None],[1,'']], ['x','y'], [0,1], 'automatic')
    assert not r['suggestions']

@pytest.mark.parametrize('eligible', [[0,0], [1], [-1]])
def test_invalid_roles(eligible):
    with pytest.raises(ValueError): encoding_advisor([[1]], ['x'], eligible, 'expert')

def test_histogram():
    r=comparison_histogram([1,2,None,4],[2,3,9,None],4)
    assert sum(r['before'])==sum(r['after'])==r['paired']==2
    assert r['excluded']==2 and len(r['edges'])==5

def test_unpaired():
    with pytest.raises(ValueError): comparison_histogram([1],[1,2])
