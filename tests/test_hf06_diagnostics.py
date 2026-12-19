import json
import pytest
from xtrust.science.diagnostics import quality, numeric_diagnostics
from xtrust.application.scientific import report
from xtrust.application.explorer import Explorer


def test_quality():
    rows=[('1',''),('1',''),('inf','x'),('2','y')]
    q=quality(rows,['a','b'])
    assert q['duplicate_rows']==1 and q['rows_with_missing']==2
    assert q['column_quality'][0]['infinite']==1
    assert q['column_quality'][1]['missing_rate']==.5
    assert q['missing_patterns'][0]['count']==2


def test_empty_and_ragged():
    assert quality([],['a'])['column_quality'][0]['missing_rate'] is None
    with pytest.raises(ValueError): quality([('a','b')],['a'])


def test_numeric():
    d=numeric_diagnostics([(str(i),str(-i)) for i in [1,2,3,4,100]],0,1)
    assert d['mad']==1 and d['modified_z_outliers']==1
    assert d['kendall']['tau']==pytest.approx(-1)
    assert 0<=d['shapiro']['p_value']<=1


def test_degenerate():
    d=numeric_diagnostics([('1','2')]*5,0,1)
    assert d['mad']==0 and d['modified_z_outliers'] is None and d['shapiro'] is None and d['kendall'] is None


def test_report():
    rows=[('1','2'),('2','3'),('3','4')]
    e=Explorer(rows,['numeric','numeric'])
    d=json.loads(report(e,['a','b'],0,1))
    assert d['quality']['rows']==3 and d['diagnostics']['kendall']['n']==3
    assert e.records==rows
