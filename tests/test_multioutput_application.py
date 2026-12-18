import pytest
from xtrust.application.multioutput import run_multioutput


def test_records():
    rows=[{'x':i,'a':i*2,'b':i*3} for i in range(30)]
    folds=[{'train_indices':list(range(20)), 'evaluation_indices':list(range(20,30))}]
    r=run_multioutput(rows,['x'],['a','b'],folds,'multioutput_regression')
    assert len(r['folds'][0]['predictions'])==10
    assert r['targets']==['a','b']
    with pytest.raises(ValueError):
        run_multioutput(rows,['a'],['a','b'],folds,'multioutput_regression')


def test_numeric_holdout():
    from xtrust.application.multioutput import run_numeric_holdout
    rows=[{'x':i,'a':i*2,'b':i*3} for i in range(40)]
    r=run_numeric_holdout(rows,['x'],['a','b'],'multioutput_regression',name='linear')
    assert r['validation_rows']==10
    assert len(r['per_target'])==2
    assert r['per_target'][0]['MAE']<1e-8
    assert r==run_numeric_holdout(rows,['x'],['a','b'],'multioutput_regression',name='linear')
    with pytest.raises(ValueError):
        run_numeric_holdout(rows,['a'],['a','b'],'multioutput_regression')


def test_holdout_report_curves():
    from xtrust.application.multioutput import run_numeric_holdout
    rows=[{'x':i,'a':i%2,'b':(i//2)%2} for i in range(100)]
    r=run_numeric_holdout(rows,['x'],['a','b'],'multilabel')
    assert r['training_rows']==75 and r['validation_rows']==25
    assert r['fit_scope']=='fold_train_only'
    assert r['model']=='logistic'
    assert all(row['roc'] and row['pr'] for row in r['per_label'])


def test_report_export(tmp_path):
    import json
    from xtrust.application.multioutput import run_numeric_holdout, export_holdout_report
    rows=[{'x':i,'a':i*2,'b':i*3} for i in range(40)]
    result=run_numeric_holdout(rows,['x'],['a','b'],'multioutput_regression')
    path=tmp_path/'report.json'
    export_holdout_report(result,path)
    report=json.loads(path.read_text(encoding='utf-8'))
    assert report['schema']=='xtrust-multitarget-report-v1'
    assert report['metrics']==result['metrics']
    assert 'predictions' not in report
    with pytest.raises(ValueError): export_holdout_report({},path)


@pytest.mark.parametrize("protected", ["x", "a", "b"])
def test_holdout_protected_roles(protected):
    from xtrust.application.multioutput import run_numeric_holdout
    rows=[{'x':i,'a':i*2,'b':i*3} for i in range(40)]
    with pytest.raises(ValueError, match="Identifier"):
        run_numeric_holdout(rows,['x'],['a','b'],'multioutput_regression',protected_columns=[protected])
