import numpy as np
import pytest
from xtrust.science.relationships import multicollinearity, numeric_relationship, categorical_relationship


def test_singular():
    rows=[[i,2*i,1] for i in range(20)]
    r=multicollinearity(rows,[0,1,2]); assert r['features'][0]['status']=='singular'; assert r['features'][2]['status']=='constant'; assert r['condition_number'] is None


def test_independent():
    rows=[[i,j] for i in range(5) for j in range(5)]
    r=multicollinearity(rows,[0,1]); assert r['features'][0]['vif']==pytest.approx(1); assert r['condition_number']==pytest.approx(1)


def test_numeric():
    rows=[[i,i*2] for i in range(30)]; r=numeric_relationship(rows,0,1)
    assert r['pearson']==pytest.approx(1); assert r['kendall']==pytest.approx(1); assert r['mutual_information_nats']>0


def test_categorical():
    r=categorical_relationship([['a','x'],['b','y']]*20,0,1); assert r['cramers_v']==pytest.approx(1)


def test_missing_and_budget():
    assert not numeric_relationship([[None,1]]*5,0,1)['available']
    with pytest.raises(ValueError): multicollinearity([[1,2]]*2,[0,1])
