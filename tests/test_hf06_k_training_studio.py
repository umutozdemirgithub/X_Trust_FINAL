from copy import deepcopy
import pytest
from test_hf06_j_model_search import fixture
from xtrust.application.training_studio import prepare_queue, run_queue


def test_queue_real_fit():
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{'alpha':1.0}}, {'name':'ridge','params':{'alpha':2.0}}])
    events=[]; r=run_queue(*f,c,progress=events.append)
    assert len(r['results'])==2 and len(events)==6
    assert [e['fold'] for e in events]==[1,2,3,1,2,3]
    assert not r['outer_test_used'] and not r['outer_validation_used']
    bad=deepcopy(c); bad['pipeline_id']='stale'
    with pytest.raises(ValueError,match='Stale'):run_queue(*f,bad)
    with pytest.raises(ValueError,match='cancelled'):run_queue(*f,c,cancelled=lambda:True)


def test_duplicate_queue():
    f=fixture(); request={'name':'ridge','params':{}}
    with pytest.raises(ValueError,match='Duplicate'):prepare_queue(*f[1:], 'regression',[request,request])

@pytest.mark.parametrize('origin,names', [('HPO', ('ridge',)), ('AUTOML', ('ridge','linear'))])
def test_registered_search_handoff(origin,names):
    from test_hf06_j_model_search import config
    from xtrust.application.model_search import run_search
    from xtrust.application.candidate_registry import CandidateRegistry
    from xtrust.application.provenance import make_provenance
    from xtrust.application.scientific_audit import attach_artifact
    from xtrust.application.workflow import Workflow
    from xtrust.application.training_studio import prepare_search_handoff, run_search_handoff
    f=fixture(); c=config(f,origin=origin,names=names,budget=2); report=run_search(*f,c)
    wf=Workflow(); wf.start('search'); reg=CandidateRegistry()
    receipt=attach_artifact(make_provenance('search',f[1].manifest['source_sha256'],c),report,'search_report')
    reg.record_search(receipt,report,wf); wf.complete('search')
    args=(*f[1:],reg,wf,receipt,report)
    h=prepare_search_handoff(*args)
    winner=next(t for t in report['trials'] if t['trial_id']==report['best_trial'])
    assert h['queue']['requests']==[{'name':winner['model'],'params':winner['parameters']}]
    result=run_search_handoff(f[0],*args,h)
    assert result['handoff']==h and not result['outer_test_used']
    bad=deepcopy(h); bad['queue']['requests'][0]['params']['alpha']=999
    with pytest.raises(ValueError,match='modified'):run_search_handoff(f[0],*args,bad)
    wf.update('prep','changed')
    with pytest.raises(ValueError,match='current'):prepare_search_handoff(*args)


def test_lifecycle_and_measured_progress():
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    events=[]; run_queue(*f,c,lifecycle=events.append)
    assert [e['state'] for e in events]==['RUNNING']*4+['COMPLETE']
    assert [e['completed_folds'] for e in events]==[0,1,2,3,3]
    assert events[-1]['percent']==100
    assert all(e['rss_bytes']>0 and e['cpu_percent']>=0 for e in events)
    assert all('metrics' in e for e in events[1:-1])


def test_lifecycle_cancellation_no_result():
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    events=[]
    with pytest.raises(ValueError,match='cancelled'):
        run_queue(*f,c,lifecycle=events.append,cancelled=lambda:True)
    assert [e['state'] for e in events]==['RUNNING','CANCELLED']
    assert events[-1]['percent']==0


def test_retained_telemetry_isolated_from_callback():
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    def mutate(event):
        event.clear()
    result=run_queue(*f,c,lifecycle=mutate)
    events=result['telemetry']
    assert [e['completed_folds'] for e in events]==[0,1,2,3,3]
    assert events[-1]['state']=='COMPLETE'
    assert all(e['rss_bytes']>0 for e in events)
    assert all(e['curves']=={} for e in events[1:-1])
    assert [e['elapsed_seconds'] for e in events]==sorted(e['elapsed_seconds'] for e in events)


def test_mlp_real_curve_telemetry():
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'mlp','params':{}}])
    result=run_queue(*f,c)
    for event,fold in zip(result['telemetry'][1:-1],result['results'][0]['folds']):
        assert event['curves']['training_loss']==fold['training_loss']
        assert len(event['curves']['training_loss']['values'])>0
        assert 'validation_loss' not in event['curves']


def test_validation_receipt_roundtrip(tmp_path):
    from xtrust.application.training_receipt import make_receipt, export_receipt, load_receipt
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    result=run_queue(*f,c); receipt=make_receipt(result,*f[1:]); path=tmp_path/'receipt.json'
    export_receipt(path,receipt,*f[1:]); assert load_receipt(path,*f[1:])==result
    assert not receipt['payload']['executable_model']
    with pytest.raises(FileExistsError): export_receipt(path,receipt,*f[1:])
    path.write_text(path.read_text().replace('validation_only','test'))
    with pytest.raises(ValueError,match='digest'): load_receipt(path,*f[1:])


def test_receipt_rejects_rehashed_forged_membership():
    from xtrust.application.training_receipt import make_receipt
    from xtrust.application.candidate_registry import digest
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    result=run_queue(*f,c)
    folds=result['results'][0]['folds']
    folds[0]['train_ids']=folds[0]['train_ids'][1:]
    result['membership_sha256']=digest([(sorted(v['train_ids']),sorted(v['evaluation_ids'])) for v in folds])
    with pytest.raises(ValueError,match='locked fold membership'): make_receipt(result,*f[1:])


def test_verified_training_report():
    from xtrust.application.training_receipt import make_receipt
    from xtrust.application.training_report import training_report
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    result=run_queue(*f,c); receipt=make_receipt(result,*f[1:])
    report=training_report(receipt,*f[1:])
    assert report['completed_folds']==3
    assert report['sampled_peak_rss_bytes']==max(e['rss_bytes'] for e in result['telemetry'])
    assert report['models'][0]['folds'][0]['metrics']==result['results'][0]['folds'][0]['metrics']
    assert report['scope']=='validation_only' and not report['outer_test_used']
    receipt['sha256']='invalid'
    with pytest.raises(ValueError,match='digest'): training_report(receipt,*f[1:])


def test_training_report_export(tmp_path):
    import json
    from xtrust.application.training_receipt import make_receipt
    from xtrust.application.training_report import export_training_report
    f = fixture()
    c = prepare_queue(*f[1:], 'regression', [{'name': 'ridge', 'params': {}}])
    receipt = make_receipt(run_queue(*f, c), *f[1:])
    path = tmp_path / 'report.json'
    report = export_training_report(path, receipt, *f[1:])
    assert json.loads(path.read_text(encoding='utf-8')) == report
    with pytest.raises(FileExistsError):
        export_training_report(path, receipt, *f[1:])
    receipt['sha256'] = 'invalid'
    rejected = tmp_path / 'rejected.json'
    with pytest.raises(ValueError, match='digest'):
        export_training_report(rejected, receipt, *f[1:])
    assert not rejected.exists()


def test_manual_ready_handoff_context():
    from xtrust.application.training_studio import prepare_manual_handoff
    from xtrust.application.candidate_registry import CandidateRegistry
    from xtrust.application.provenance import make_provenance
    from xtrust.application.workflow import Workflow
    f = fixture(); _, p, roles, registry, protocol = f
    q = prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{'alpha':2.0}}])
    c = dict(task='regression', model='ridge', parameters={'alpha':2.0}, **{k:q['plan'][k] for k in ('mode','k','seed','gap')},
             role_identity=roles.identity, pipeline_id=q['pipeline_id'], split_id=protocol.split_id,
             validation_id=protocol.validation_id, feature_draft=None, feature_approval_id=None)
    wf = Workflow(); reg = CandidateRegistry()
    run = make_provenance('model', q['source'], c)
    reg.register_draft(run,wf); reg.ready(run,wf)
    args = (*f[1:],reg,wf)
    assert prepare_manual_handoff(*args,run)['queue'] == q
    bad = make_provenance('model', q['source'], {**c,'parameters':{'alpha':3.0}})
    with pytest.raises(ValueError): prepare_manual_handoff(*args,bad)
    wf.update('prep','changed')
    with pytest.raises(ValueError,match='READY'): prepare_manual_handoff(*args,run)


@pytest.mark.parametrize('outcome', ['complete', 'cancel', 'stale'])
def test_manual_lifecycle(outcome):
    from xtrust.application.training_studio import prepare_manual_handoff, run_manual_handoff
    from xtrust.application.candidate_registry import CandidateRegistry
    from xtrust.application.provenance import make_provenance
    from xtrust.application.workflow import Workflow
    f = fixture(); _, p, roles, registry, protocol = f
    q = prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{'alpha':2.0}}])
    c = dict(task='regression', model='ridge', parameters={'alpha':2.0}, **{k:q['plan'][k] for k in ('mode','k','seed','gap')}, role_identity=roles.identity, pipeline_id=q['pipeline_id'], split_id=protocol.split_id, validation_id=protocol.validation_id, feature_draft=None, feature_approval_id=None)
    wf = Workflow(); reg = CandidateRegistry()
    run = make_provenance('model', q['source'], c)
    reg.register_draft(run,wf); reg.ready(run,wf)
    h = prepare_manual_handoff(*f[1:],reg,wf,run)
    args = (*f,reg,wf,run,h)
    if outcome == 'complete':
        result = run_manual_handoff(*args)
        assert wf.current('model')
        assert reg.snapshot(wf)[0]['execution_state'] == 'EVALUATED'
        assert result['artifact']['id'] == reg.snapshot(wf)[0]['experiment_id']
    else:
        callbacks = {'cancelled':lambda:True} if outcome == 'cancel' else {'progress':lambda _:wf.update('prep','changed')}
        with pytest.raises(ValueError): run_manual_handoff(*args,**callbacks)
        assert not wf.current('model')
        assert reg.snapshot(wf)[0]['execution_state'] == ('CANCELLED' if outcome=='cancel' else 'FAILED')


def test_split_manual_comparison_worker():
    from concurrent.futures import ThreadPoolExecutor
    from xtrust.application.training_studio import (prepare_manual_handoff, begin_manual_handoff, finish_manual_handoff)
    from xtrust.application.candidate_registry import CandidateRegistry
    from xtrust.application.provenance import make_provenance
    from xtrust.application.workflow import Workflow
    f = fixture(); _, p, roles, registry, protocol = f
    models = [{'name':'ridge','params':{'alpha':2.0}}, {'name':'linear','params':{}}]
    q = prepare_queue(*f[1:], 'regression', models)
    c = dict(task='regression', models=models, **{k:q['plan'][k] for k in ('mode','k','seed','gap')}, role_identity=roles.identity, pipeline_id=q['pipeline_id'], split_id=protocol.split_id, validation_id=protocol.validation_id, feature_draft=None, feature_approval_id=None)
    wf = Workflow(); reg = CandidateRegistry()
    run = make_provenance('comparison', q['source'], c)
    reg.register_draft(run,wf); reg.ready(run,wf)
    h = prepare_manual_handoff(*f[1:],reg,wf,run)
    ticket = begin_manual_handoff(*f[1:],reg,wf,run,h)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(run_queue,*f,h['queue']).result()
    assert all(r['execution_state']=='TRAINING' for r in reg.snapshot(wf))
    published = finish_manual_handoff(reg,wf,ticket,result)
    assert wf.current('comparison')
    assert len(published['artifact']['experiments'])==2
    assert all(r['execution_state']=='EVALUATED' for r in reg.snapshot(wf))


def test_report_scientific_summary():
    from statistics import mean, stdev
    from xtrust.application.training_receipt import make_receipt
    from xtrust.application.training_report import training_report, _fold_summary
    f=fixture(); c=prepare_queue(*f[1:], 'regression', [{'name':'ridge','params':{}}])
    result=run_queue(*f,c); report=training_report(make_receipt(result,*f[1:]),*f[1:])
    assert report['source_sha256']==c['source']
    assert report['pipeline_id']==c['pipeline_id']
    assert report['validation_plan']==c['plan']
    for key, stats in report['models'][0]['metric_summary'].items():
        values=[fold['metrics'][key] for fold in result['results'][0]['folds']]
        valid=[v for v in values if v is not None]
        assert stats['n']==len(valid) and stats['missing']==3-len(valid)
        assert stats['mean']==(pytest.approx(mean(valid)) if valid else None)
        assert stats['sample_std']==(pytest.approx(stdev(valid)) if len(valid)>1 else None)
    assert _fold_summary([{'metrics':{'x':1}}, {'metrics':{}}])['x']==dict(n=1,missing=1,mean=1,sample_std=None)
