import pytest
from xtrust.science.preprocessing import prepare
from xtrust.science.validation import plan_validation
from xtrust.science.model_training import refit_fold
from xtrust.science.fitted_pipeline import from_prepared, transform


def test_wide_selection_and_replay():
    cols=['y']+[f'x{i}' for i in range(99)]
    rows=[[str(i+j) for j in range(100)] for i in range(60)]
    excluded=list(range(6,100))
    p=prepare(rows,cols,'a'*64,0,-1,'random',70,15,42,False,[], -1,excluded)
    assert p.columns==cols[:6]
    assert p.manifest['excluded_features']==excluded
    assert not p.manifest['pipeline_spec']
    envelope=from_prepared(p)
    assert transform(envelope,cols,rows)==(cols[:6],[r[:6] for r in rows])
    plan=plan_validation(rows,p,'kfold',5,42)
    for fold in plan['folds']:
        f=refit_fold(rows,p.manifest,fold)
        assert f.columns==p.columns

@pytest.mark.parametrize('excluded',[[0],[1,1],[100],list(range(1,100))])
def test_invalid_selection(excluded):
    with pytest.raises(ValueError):
        prepare([[str(i+j) for j in range(100)] for i in range(20)], ['y']+[f'x{i}' for i in range(99)],'a'*64,0,-1,'random',70,15,42,False,[],-1,excluded)


def test_500_columns_selection_and_replay():
    cols=['y']+[f'x{i}' for i in range(499)]
    rows=[[str(i*(j+1)+j) for j in range(500)] for i in range(60)]
    p=prepare(rows,cols,'b'*64,0,-1,'random',70,15,42,False,[], -1,list(range(11,500)))
    assert p.columns==cols[:11]
    assert len(p.manifest['excluded_features'])==489
    assert transform(from_prepared(p),cols,rows)==(cols[:11],[r[:11] for r in rows])
    for fold in plan_validation(rows,p,'kfold',5,42)['folds']:
        assert refit_fold(rows,p.manifest,fold).columns==p.columns


def test_chronological_timestamp_excluded_in_fold_refit():
    from datetime import datetime, timedelta
    cols=['y','x','timestamp','unused']
    rows=[[str(i*2),str(i),(datetime(2024,1,1)+timedelta(hours=i)).isoformat(),str(i+1)] for i in range(80)]
    p=prepare(rows,cols,'c'*64,0,-1,'chronological',70,15,42,False,[],2,[3])
    from xtrust.science.model_training import _matrix
    assert _matrix(p,'train','regression')[3]==['x']
    assert transform(from_prepared(p),cols,rows)[0]==p.columns
    for fold in plan_validation(rows,p,'walk',5,42,2)['folds']:
        fitted=refit_fold(rows,p.manifest,fold)
        assert _matrix(fitted,'train','regression')[3]==['x']
        assert _matrix(fitted,'validation','regression')[3]==['x']


def test_identifier_draft_roundtrip(tmp_path):
    from xtrust.application.preprocessing import save_plan, load_plan
    cols=['y','x','id']
    draft=dict(schema='xtrust-pipeline-draft-v1',columns=cols,target=0,group=-1,mode='random',train=70,validation=15,seed=42,dedup=False,steps=[],excluded_features=[2],identifier_column=2)
    path=tmp_path/'draft.json'
    save_plan(draft,cols,path)
    assert load_plan(cols,path)==draft
    with pytest.raises(ValueError):
        save_plan(dict(draft,excluded_features=[]),cols,tmp_path/'bad.json')


def test_identifier_experiment_and_importance_provenance():
    from xtrust.science.model_training import run_experiment
    cols=['y','x','id','unused']
    rows=[[str(2*i+1),str(i),str(1000+i),str(i%7)] for i in range(100)]
    p=prepare(rows,cols,'d'*64,0,-1,'random',70,15,42,False,[],-1,[2,3],identifier_column=2)
    assert p.manifest['identifier_column']=='id'
    assert from_prepared(p)['payload']['training_provenance']['identifier_column']=='id'
    r=run_experiment(rows,p,'regression','tree_reg','kfold',4,42,0,{})
    assert r['identifier_column']=='id'
    assert all(f['features']==['x'] and set(f['native_importance'])=={'x'} for f in r['folds'])
    with pytest.raises(ValueError):
        prepare(rows,cols,'d'*64,0,-1,'random',70,15,42,False,[],-1,[3],identifier_column=2)
