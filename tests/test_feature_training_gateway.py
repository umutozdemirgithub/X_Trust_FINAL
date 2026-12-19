import pytest
from test_pipeline_registry import fixture
from test_locked_training import setup
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.application.preprocessing import plan_validation
from xtrust.application.feature_training import run_feature_training, approve_feature_steps

def test_gateway():
    r,p,roles,_=fixture(); rows,_,_,_=setup()
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    args=(rows,p,roles,r,lock,[{'kind':'polynomial'}],'regression')
    with pytest.raises(ValueError): run_feature_training(*args)
    r.approve(p,roles)
    approval=approve_feature_steps(p,roles,r,lock,args[5])
    result=run_feature_training(*args,feature_approval=approval)
    assert len(result['folds'])==3 and not result['outer_test_used']
    assert all(f['feature_manifest']['sha256'] for f in result['folds'])
    r.invalidate()
    with pytest.raises(ValueError): run_feature_training(*args)

@pytest.mark.parametrize('mode',['group','walk','sliding'])
def test_advanced_gateway(mode):
    from types import SimpleNamespace
    from datetime import date,timedelta
    from xtrust.science.preprocessing import prepare
    from xtrust.application.pipeline_registry import PipelineRegistry
    temporal=mode!='group'
    rows=[[str(i),str(i//4),(date(2024,1,1)+timedelta(days=i)).isoformat(),str(i*2+5)] for i in range(120)]
    p=prepare(rows,['x','group','time','y'],'b'*64,3,-1 if temporal else 1,'chronological' if temporal else 'random',70,15,5,False,[],2 if temporal else -1,[1] if temporal else [2])
    roles=SimpleNamespace(identity='roles',dataset_id=p.manifest['source_sha256']); p.manifest['role_identity']='roles'
    r=PipelineRegistry(); split=LockedProtocol.from_prepared(p); r.publish(roles.dataset_id,roles.identity,split.split_id,[]); r.approve(p,roles)
    lock=split.with_validation(plan_validation(rows,p,mode,3,5,2 if temporal else -1,1 if temporal else 0))
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'regression',feature_approval=a)
    assert len(result['folds'])==3
    with pytest.raises(ValueError,match='feature approval'): run_feature_training(rows,p,roles,r,lock,[],'regression',feature_approval=a)

@pytest.mark.parametrize('mode',['stratified','stratified_group'])
def test_classification_gateway(mode):
    from types import SimpleNamespace
    from xtrust.science.preprocessing import prepare
    from xtrust.application.pipeline_registry import PipelineRegistry
    rows=[[str((i//4)%2*1000+i),str(i//4),str((i//4)%2)] for i in range(160)]
    p=prepare(rows,['x','group','y'],'c'*64,2,1,'random',70,15,42,False,[])
    roles=SimpleNamespace(identity='roles',dataset_id=p.manifest['source_sha256']); p.manifest['role_identity']='roles'
    r=PipelineRegistry(); split=LockedProtocol.from_prepared(p); r.publish(roles.dataset_id,roles.identity,split.split_id,[]); r.approve(p,roles)
    plan=plan_validation(rows,p,mode,3,42)
    lock=split.with_validation(plan)
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'classification',feature_approval=a)
    assert len(result['folds'])==3 and not result['outer_test_used']
    for f, expected in zip(result['folds'],plan['folds']):
        assert f['train_ids']==expected['train_ids'] and f['validation_ids']==expected['validation_ids']
        assert 0<=f['score']<=1
        assert 'group' not in f['columns']
        if mode=='stratified_group':
            assert not {rows[i-1][1] for i in f['train_ids']} & {rows[i-1][1] for i in f['validation_ids']}

@pytest.mark.parametrize('name,params',[('linear',{}),('tree_reg',{}),('rf',{'n_estimators':10})])
def test_catalog_gateway(name,params):
    r,p,roles,_=fixture(); rows,_,_,_=setup()
    r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]
    approval=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'regression',feature_approval=approval,model_name=name,parameters=params)
    assert result['model_name']==name and len(result['folds'])==3
    assert not result['outer_test_used']

@pytest.mark.parametrize('name,params',[('svr',{}),('extra',{'n_estimators':10}),('gboost',{'n_estimators':10}),('hist',{'max_iter':10})])
def test_application_feature_route(name,params):
    from xtrust.application.model_training import run_feature_experiment
    r,p,roles,_=fixture(); rows,_,_,_=setup()
    r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]
    approval=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_experiment(rows,p,roles,r,lock,steps,'regression',feature_approval=approval,model_name=name,parameters=params)
    assert result['model_name']==name and len(result['folds'])==3
    assert result['feature_approval_id']==approval.identity and not result['outer_test_used']
    with pytest.raises(ValueError,match='feature approval'):
        run_feature_experiment(rows,p,roles,r,lock,[],'regression',feature_approval=approval,model_name=name,parameters=params)

@pytest.mark.parametrize('steps',[[{'kind':'unknown'}],[{'kind':'filter','method':'unknown'}],[{'kind':'polynomial','typo':2}],[{'kind':'mathematical'}]])
def test_invalid_draft_rejected_before_approval(steps):
    r,p,roles,_=fixture(); rows,_,_,_=setup()
    r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    with pytest.raises(ValueError):
        approve_feature_steps(p,roles,r,lock,steps)


def test_selected_experiment_dispatch():
    import json
    from xtrust.application.model_training import run_selected_experiment
    r,p,roles,_=fixture(); rows,_,_,_=setup(); r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    args=(rows,p,roles,r,lock,'regression','ridge','kfold',3,42,0,{})
    result=run_selected_experiment(*args,json.dumps(steps),a)
    assert result['feature_approval_id']==a.identity
    assert not run_selected_experiment(*args)['outer_test_used']
    with pytest.raises(ValueError): run_selected_experiment(*args,json.dumps(steps))
    with pytest.raises(ValueError): run_selected_experiment(*args,'[]',a)
    with pytest.raises(ValueError): run_selected_experiment(*args,None,a)
    r.invalidate()
    with pytest.raises(ValueError): run_selected_experiment(*args,json.dumps(steps),a)


def test_feature_report_export(tmp_path):
    import json, csv, io
    from zipfile import ZipFile
    from xtrust.application.model_training import overview, report_text, export_experiment
    r,p,roles,_=fixture(); rows,_,_,_=setup(); r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'regression',feature_approval=a)
    assert overview(result)['prediction_count']==len(result['predictions'])
    assert json.loads(report_text(result))['feature_approval_id']==a.identity
    path=tmp_path/'feature.zip'; export_experiment(result,path)
    with ZipFile(path) as z:
        assert json.loads(z.read('experiment_manifest.json'))['id']==result['id']
        assert len(list(csv.DictReader(io.StringIO(z.read('predictions.csv').decode('utf-8-sig')))))==len(result['predictions'])


def test_multiclass_probability_export(tmp_path):
    import json,csv,io
    from zipfile import ZipFile
    from xtrust.application.model_training import export_experiment
    result={'id':'multiclass','charts':{},'predictions':[{'record':1,'fold':1,'actual':2,'predicted':2,'probabilities':[.1,.2,.7]}]}
    path=tmp_path/'multi.zip'; export_experiment(result,path)
    with ZipFile(path) as z:
        row=next(csv.DictReader(io.StringIO(z.read('predictions.csv').decode('utf-8-sig'))))
        assert json.loads(row['probabilities'])==[.1,.2,.7]


def test_feature_arena_and_history_contract():
    import json
    from xtrust.application.comparison import compare
    r,p,roles,_=fixture(); rows,_,_,_=setup(); r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    args=(rows,p,'regression',[{'name':'ridge'},{'name':'svr'}],['MAE','fit_ms'],'kfold',3,42,0)
    result=compare(*args,protocol=lock,feature_context=(roles,r,json.dumps(steps),a))
    assert len(result['rows'])==2
    for experiment in result['experiments']:
        assert experiment['feature_approval_id']==a.identity
        assert all(k in experiment for k in ('id','model','task','mode','target','created_utc','elapsed_ms'))
        assert not experiment['outer_test_used']
    r.invalidate()
    with pytest.raises(ValueError):
        compare(*args,protocol=lock,feature_context=(roles,r,json.dumps(steps),a))


def test_feature_scientific_diagnostics():
    r,p,roles,_=fixture(); rows,_,_,_=setup(); r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=[{'kind':'polynomial'}]; a=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'regression',feature_approval=a)
    assert len(result['charts']['feature_count_before'])==3
    assert result['charts']['feature_variance_ratio']==[]
    for f in result['folds']:
        d=f['feature_diagnostics']
        assert d['after_count']>=d['before_count']
        assert d['advisor']['scope']=='training_only' and d['advisor']['review_only']
        assert len(d['advisor']['graphics']['variance'])==d['before_count']

@pytest.mark.parametrize('reduction',[False,True])
def test_selection_stability_gateway(reduction):
    r,p,roles,_=fixture(); rows,_,_,_=setup(); r.approve(p,roles)
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'kfold',3,42))
    steps=([{'kind':'reduction','method':'pca','components':1}] if reduction else [])+[{'kind':'filter','method':'variance'}]
    a=approve_feature_steps(p,roles,r,lock,steps)
    result=run_feature_training(rows,p,roles,r,lock,steps,'regression',feature_approval=a)
    if reduction:
        assert result['selection_stability']==[]
    else:
        s=result['selection_stability'][0]
        assert s['scope']=='fold_train_only' and s['resamples']==3
        assert s['jaccard']==1 and all(v==1 for v in s['frequency'].values())
