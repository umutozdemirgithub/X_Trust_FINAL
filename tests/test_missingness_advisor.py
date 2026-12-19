import pytest
from xtrust.application.missingness_advisor import missingness_advice
from xtrust.application.analysis_advisor import advise
from xtrust.science.diagnostics import quality
from xtrust.science.missingness import missingness

@pytest.mark.parametrize('mode',['automatic','smart_guided','expert'])
def test_candidates(mode):
    r=quality([['1','a',''],['','b',''],['3','','']],['x','cat','empty'])
    a=missingness_advice(r,mode)
    assert {'numeric_candidates','categorical_candidates','all_missing','indicator_candidate'} <= {i['code'] for i in a}
    assert not any(i['code']=='numeric_candidates' and i['evidence']['column']=='empty' for i in a)
    assert all(i['en'] and i['tr'] for i in a)

def test_association_and_scope():
    r=missingness([['',str(i)] for i in range(10)]+[['1',str(i)] for i in range(20,30)],['a','b'],0,1)
    assert 'missingness_association' in {i['code'] for i in advise(dict(scope='train_only',method='missingness',result=r))}
    with pytest.raises(ValueError): advise(dict(scope='test',method='missingness',result=r))
    with pytest.raises(ValueError): missingness_advice(r,'invalid')
