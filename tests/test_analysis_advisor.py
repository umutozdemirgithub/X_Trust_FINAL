import pytest
from xtrust.application.analysis_advisor import advise, scientific_report
from xtrust.application.advanced_analysis import advanced_json
from test_locked_training import setup
import json


def report(method,result):
    return dict(scope='train_only',method=method,result=result,split_id='s',validation_id='v')


def test_priority_and_bilingual():
    r=report('leakage',{'issues':[{'kind':'proxy','severity':'review'},{'kind':'overlap','severity':'critical'}]})
    assert [i['severity'] for i in advise(r)]==['critical','review']
    assert 'Split ID: s' in scientific_report(r,'en')
    assert 'kritik ihlalleri' in scientific_report(r,'tr')
    r['scope']='test'
    with pytest.raises(ValueError): advise(r)


def test_thresholds():
    assert advise(report('target_classification',{'imbalance_ratio':3}))[0]['code']=='imbalance'
    assert not advise(report('target_classification',{'imbalance_ratio':2}))
    assert advise(report('vif',{'features':{'a':{'status':'singular','vif':None}}}))[0]['code']=='vif'
    assert advise(report('normality',{'available':True,'anderson':{'statistic':2,'critical_values':[1],'significance_levels':[5]}}))[0]['code']=='normality'


def test_integration():
    rows,p,_,lock=setup()
    r=json.loads(advanced_json(rows,p,lock,'quality',0,1))
    assert set(r['reports'])=={'en','tr'} and 'advisor' in r
    assert lock.validation_id in r['reports']['tr']
