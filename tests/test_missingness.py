import copy
import pytest
from xtrust.science.missingness import missingness
from xtrust.application.advanced_analysis import advanced_json
from test_locked_training import setup


def test_patterns_and_association():
    rows=[['',str(i)] for i in range(10)]+[['1',str(i)] for i in range(20,30)]+[['','']]*3
    r=missingness(rows,['a','b'],0,1)
    assert r['missing_counts']==[13,3]
    assert r['indicator_table']==[[10,0],[10,3]]
    assert r['observed_test']['p_value']<.01
    assert r['mechanism']=='not_identified'


def test_degenerate_and_invalid():
    r=missingness([['1','2']]*6,['a','b'],0,1)
    assert r['indicator_p_value'] is None and r['observed_test'] is None
    with pytest.raises(ValueError): missingness([['1','2']],['a','b'],0,0)


def test_training_isolation():
    rows,p,_,lock=setup()
    before=advanced_json(rows,p,lock,'missingness',0,1)
    rows=copy.deepcopy(rows)
    for i,_ in p.partitions['test']: rows[i-1][0]=''
    assert advanced_json(rows,p,lock,'missingness',0,1)==before
