import json
import pytest
from xtrust.science.categorical_encoding import fit_categorical


def test_frozen_onehot():
    e = fit_categorical(['b','a','b',''])
    assert e.transform(['a','b',None,'c']) == ((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1))
    assert e.categories == ('a','b')
    assert json.loads(json.dumps(e.provenance()))['fit_scope'] == 'train_only'


def test_explicit_ordinal():
    e = fit_categorical(['low','high','medium'], 'ordinal', order=['low','medium','high'])
    assert e.transform(['high','low','new',' ']) == (2,0,-1,-2)
    assert e.explicit_order


def test_default_order_deterministic():
    assert fit_categorical(['b','a'],'ordinal') == fit_categorical(['a','b'],'ordinal')


@pytest.mark.parametrize('values,kwargs', [([],{}), ([' '],{}), (list(map(str,range(33))),{}), (['a'*257],{}), ([1],{}), (['a'],{'method':'bad'}), (['a'],{'order':['a']}), (['a','b'],{'method':'ordinal','order':['a','a']}), (['a'],{'method':'ordinal','order':['a','b']})])
def test_invalid(values,kwargs):
    with pytest.raises(ValueError):
        fit_categorical(values,**kwargs)
