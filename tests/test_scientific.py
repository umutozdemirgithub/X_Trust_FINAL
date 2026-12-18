from xtrust.science.statistics import describe, correlation
from xtrust.application.scientific import report
from xtrust.application.explorer import Explorer
import json
import pytest

def test_statistics():
    r=[(str(x),) for x in [1,2,3,4,5]]+[('',),('NaN',)]
    d=describe(r,0)
    assert d['mean']==3 and d['variance']==2.5 and d['q1']==2 and d['q3']==4
    assert d['missing']==1 and d['invalid']==1 and d['finite']==5
    assert d['skewness']==pytest.approx(0)
    assert d['excess_kurtosis']==pytest.approx(-1.2)

def test_correlation():
    r=[('1','4'),('2','3'),('2','3'),('4','1'),('','2')]
    c=correlation(r,0,1)
    assert c['n']==4 and c['pearson']==pytest.approx(-1) and c['spearman']==pytest.approx(-1)
    assert correlation([('1','2'),('1','3')],0,1)['pearson'] is None

def test_report_read_only():
    r=[('1','2'),('','3')]; e=Explorer(r,['numeric','numeric'])
    assert json.loads(report(e,['a','b'],0,1))['statistics']['missing']==1
    assert e.records==r
