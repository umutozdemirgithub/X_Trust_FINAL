import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.model_training import run_experiment

@pytest.mark.parametrize('model',['logistic','tree','xgb','lgbm','cat','mlp'])
def test_three_classes(model):
    rows=[[str(i%3*10+(i//3)%7*.1),str(i%11),['alpha','beta','gamma'][i%3]] for i in range(180)]
    p=prepare(rows,['x','z','y'],'a'*64,2,-1,'stratified',70,15,42,False,[{'column':0,'method':'standard'}])
    result=run_experiment(rows,p,'classification',model,'stratified',3,42,0,{})
    assert len(result['labels'])==3 and result['positive_label'] is None
    assert len(result['charts']['per_class'])==3
    assert result['metrics']['Accuracy']>.8
    assert all(abs(sum(row['probabilities'])-1)<1e-6 for row in result['predictions'])
    assert all(not set(f['train_ids'])&set(f['evaluation_ids']) for f in result['folds'])
