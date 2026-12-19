import csv
import io
import pytest
from xtrust.science.cnn_reporting import arena_summary, arena_csv

@pytest.mark.parametrize('task,metric,first',[('regression','rmse','cnn'),('classification','accuracy','linear')])
def test_ranking_csv(task,metric,first):
    f=dict(metrics={'cnn':{metric:.2},'linear':{metric:.8}},truth=[1,2],target_indices=[9,10],predictions={'cnn':[1,2],'linear':[2,1]})
    report=dict(manifest=dict(task=task),folds=[f,f])
    assert arena_summary(report)[0]['model']==first
    rows=list(csv.DictReader(io.StringIO(arena_csv(report))))
    assert len(rows)==8 and rows[-1]['fold']=='2' and rows[-1]['target_index']=='10'
    f['predictions']['cnn']=[1]
    with pytest.raises(ValueError): arena_csv(report)


def test_prediction_series():
    from xtrust.science.cnn_reporting import prediction_series
    f=dict(truth=['a','b'],target_indices=[9,12],predictions={'cnn':['b','b']})
    r=dict(manifest=dict(task='classification'),folds=[f])
    assert prediction_series(r)==[dict(fold=1,model='cnn',indices=[9,12],truth=['a','b'],prediction=['b','b'],classification=True)]
    f['predictions']=['a']
    with pytest.raises(ValueError): prediction_series(r)
