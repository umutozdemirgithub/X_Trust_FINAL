import pytest
from xtrust.science.imputation_policy import imputation_policy

ROWS=[['1','a',''],['2','b',''],['3','c',''],['4','d',''],['','','']]

def test_modes():
    a=imputation_policy(ROWS,['x','cat','target'],[0,1],'automatic')
    assert a['draft_steps']==[{'column':0,'method':'median'},{'column':1,'method':'mode'}]
    assert a['approval_required']
    assert not imputation_policy(ROWS,['x','cat','target'],[0,1],'smart_guided')['draft_steps']
    assert not imputation_policy(ROWS,['x','cat','target'],[0,1],'expert')['suggestions']

def test_review():
    a=imputation_policy(ROWS,['x','cat','empty'],[2],'automatic')
    assert not a['draft_steps'] and a['reviews'][0]['column']=='empty'

def test_invalid():
    with pytest.raises(ValueError): imputation_policy(ROWS,['x','cat','target'],[3],'automatic')
