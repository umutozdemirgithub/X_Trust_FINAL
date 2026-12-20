import numpy as np
import pytest
from test_hf06_j_model_search import fixture
from xtrust.application.training_studio import prepare_queue, run_queue
from xtrust.application.training_receipt import make_receipt
from xtrust.application.final_model import fit_final, predict_transformed, export_final, load_final
from xtrust.science.model_training import _matrix
from xtrust.science.model_catalog import build, configuration

@pytest.mark.parametrize('name', ['linear','ridge','lasso','elasticnet','huber','quantile'])
def test_final_roundtrip(name,tmp_path):
    f=fixture(); c=prepare_queue(*f[1:], 'regression',[{'name':name,'params':{}}])
    receipt=make_receipt(run_queue(*f,c),*f[1:]); a=fit_final(*f,receipt,0)
    _,x,y,features=_matrix(f[1],'train','regression')
    model=build('regression',name,configuration('regression',name,{}),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    path=tmp_path/'model.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    np.testing.assert_allclose(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))
    with pytest.raises(ValueError): predict_transformed(b,x,features,'stale')
    with pytest.raises(FileExistsError): export_final(path,a)
    b['payload']['intercept']+=1
    with pytest.raises(ValueError): predict_transformed(b,x,features,c['pipeline_id'])

@pytest.mark.parametrize('multiclass',[False,True])
def test_logistic_roundtrip(multiclass,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    from xtrust.application.candidate_registry import digest
    f=fixture('classification')
    if multiclass:
        from types import SimpleNamespace
        from xtrust.science.preprocessing import prepare
        from xtrust.application.preprocessing import plan_validation
        from xtrust.domain.locked_protocol import LockedProtocol
        from xtrust.application.pipeline_registry import PipelineRegistry
        rows=[[str(i),str(i%7),str(i%5),str(i%3)] for i in range(120)]
        p=prepare(rows,['x','z','w','y'],'b'*64,3,-1,'stratified',70,15,42,False,[])
        roles=SimpleNamespace(identity='test-roles',dataset_id=p.manifest['source_sha256']); p.manifest['role_identity']=roles.identity
        lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'stratified',3,42))
        reg=PipelineRegistry();reg.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest['pipeline_spec']);reg.approve(p,roles)
        f=rows,p,roles,reg,lock
    c=prepare_queue(*f[1:],'classification',[{'name':'logistic','params':{}}])
    receipt=make_receipt(run_queue(*f,c),*f[1:]); a=fit_final(*f,receipt,0)
    _,x,y,features=_matrix(f[1],'train','classification')
    model=build('classification','logistic',configuration('classification','logistic',{}),c['plan']['seed'],len(x),len(features));model.fit(x,y)
    path=tmp_path/'logistic.json';export_final(path,a,allow_sensitive=True);b=load_final(path)
    np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-12)
    np.testing.assert_array_equal(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))
    b['payload']['classes']=['duplicate','duplicate'];b['sha256']=digest(b['payload'])
    with pytest.raises(ValueError):predict_transformed(b,x,features,c['pipeline_id'])

@pytest.mark.parametrize('task,name',[('regression','tree_reg'),('regression','rf'),('regression','extra'),('classification','tree'),('classification','rf'),('classification','extra')])
def test_tree_roundtrip(task,name,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    from xtrust.application.candidate_registry import digest
    f=fixture(task); params={} if name.startswith('tree') else {'n_estimators':10}
    c=prepare_queue(*f[1:],task,[{'name':name,'params':params}])
    receipt=make_receipt(run_queue(*f,c),*f[1:]); a=fit_final(*f,receipt,0)
    _,x,y,features=_matrix(f[1],'train',task)
    model=build(task,name,configuration(task,name,params),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    path=tmp_path/'tree.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    actual=predict_transformed(b,x,features,c['pipeline_id'])
    if task=='classification':
        np.testing.assert_array_equal(actual,model.predict(x))
        np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-12)
    else: np.testing.assert_allclose(actual,model.predict(x))
    b['payload']['trees'][0]['left'][0]=0; b['sha256']=digest(b['payload'])
    with pytest.raises(ValueError): predict_transformed(b,x,features,c['pipeline_id'])


@pytest.mark.parametrize('task',['regression','classification'])
@pytest.mark.parametrize('name',['gboost','hist','ada'])
def test_gboost_roundtrip(task,name,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture(task); params={'max_iter':10} if name=='hist' else {'n_estimators':10}
    c=prepare_queue(*f[1:],task,[{'name':name,'params':params}])
    receipt=make_receipt(run_queue(*f,c),*f[1:]); a=fit_final(*f,receipt,0)
    _,x,y,features=_matrix(f[1],'train',task)
    model=build(task,name,configuration(task,name,params),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    path=tmp_path/'boost.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    if task=='classification':
        np.testing.assert_array_equal(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))
        np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-12)
    else:
        np.testing.assert_allclose(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))

@pytest.mark.parametrize('task',['regression','classification'])
@pytest.mark.parametrize('name',['xgb','lgbm','cat'])
def test_native_roundtrip(task,name,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture(task); params={'n_estimators':10}
    c=prepare_queue(*f[1:],task,[{'name':name,'params':params}])
    receipt=make_receipt(run_queue(*f,c),*f[1:]); a=fit_final(*f,receipt,0)
    _,x,y,features=_matrix(f[1],'train',task)
    classes=sorted(set(y)) if task=='classification' else []
    model=build(task,name,configuration(task,name,params),c['plan']['seed'],len(x),len(features),len(classes)); model.fit(x,np.asarray([classes.index(v) for v in y]) if classes else y)
    path=tmp_path/'native.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    if classes:
        np.testing.assert_array_equal(predict_transformed(b,x,features,c['pipeline_id']),np.asarray(classes)[np.asarray(model.predict(x),dtype=int).ravel()])
        np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-7)
    else: np.testing.assert_allclose(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))
    with pytest.raises(ValueError): predict_transformed(b,x,features,'stale')

@pytest.mark.parametrize('task,name',[('classification','svm'),('regression','svr'),('classification','gnb')])
def test_numeric_roundtrip(task,name,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture(task); c=prepare_queue(*f[1:],task,[{'name':name,'params':{}}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    _,x,y,features=_matrix(f[1],'train',task)
    model=build(task,name,configuration(task,name,{}),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    path=tmp_path/'numeric.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    actual=predict_transformed(b,x,features,c['pipeline_id'])
    if task=='classification': np.testing.assert_array_equal(actual,model.predict(x))
    else: np.testing.assert_allclose(actual,model.predict(x),atol=1e-9)
    if name=='gnb': np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-12)
    if name=='svm':
        with pytest.raises(ValueError): predict_proba_transformed(b,x,features,c['pipeline_id'])

@pytest.mark.parametrize('task',['regression','classification'])
def test_mlp_roundtrip(task,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture(task); params={'max_iter':30,'width':8,'layers':1}
    c=prepare_queue(*f[1:],task,[{'name':'mlp','params':params}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    _,x,y,features=_matrix(f[1],'train',task)
    model=build(task,'mlp',configuration(task,'mlp',params),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    path=tmp_path/'mlp.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    actual=predict_transformed(b,x,features,c['pipeline_id'])
    if task=='classification':
        np.testing.assert_array_equal(actual,model.predict(x))
        np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-12)
    else: np.testing.assert_allclose(actual,model.predict(x))

@pytest.mark.parametrize('weights',['uniform','distance'])
def test_knn_consent_roundtrip(weights,tmp_path):
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture('classification'); params={'weights':weights}
    c=prepare_queue(*f[1:],'classification',[{'name':'knn','params':params}])
    receipt=make_receipt(run_queue(*f,c),*f[1:])
    with pytest.raises(ValueError,match='consent'): fit_final(*f,receipt,0)
    a=fit_final(*f,receipt,0,allow_training_data=True)
    _,x,y,features=_matrix(f[1],'train','classification')
    model=build('classification','knn',configuration('classification','knn',params),42,len(x),len(features));model.fit(x,y)
    path=tmp_path/'knn.json';export_final(path,a,allow_sensitive=True);b=load_final(path)
    assert b['payload']['contains_training_data'] is True
    np.testing.assert_array_equal(predict_transformed(b,x,features,c['pipeline_id']),model.predict(x))
    np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x))

@pytest.mark.parametrize('task',['regression','classification'])
def test_dnn_roundtrip(task,tmp_path):
    pytest.importorskip('torch')
    from xtrust.application.final_model import predict_proba_transformed
    f=fixture(task); params={'epochs':3,'width':8,'layers':1,'batch_norm':'on'}
    c=prepare_queue(*f[1:],task,[{'name':'dnn','params':params}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    _,x,y,features=_matrix(f[1],'train',task)
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        model=build(task,'dnn',configuration(task,'dnn',params),c['plan']['seed'],len(x),len(features)); model.fit(x,y)
    for key, value in model.network_.state_dict().items():
        np.testing.assert_array_equal(a['payload']['state'][key], value.detach().cpu().numpy())
    path=tmp_path/'dnn.json'; export_final(path,a,allow_sensitive=True); b=load_final(path)
    actual=predict_transformed(b,x,features,c['pipeline_id'])
    if task=='classification':
        np.testing.assert_array_equal(actual,model.predict(x))
        np.testing.assert_allclose(predict_proba_transformed(b,x,features,c['pipeline_id']),model.predict_proba(x),atol=1e-6)
    else: np.testing.assert_allclose(actual,model.predict(x),atol=1e-5)

@pytest.mark.parametrize('task,name',[('regression','ridge'),('classification','logistic')])
def test_raw_replay(task,name):
    from xtrust.application.final_model import bind_replay,predict_raw
    from xtrust.science.fitted_pipeline import transform
    f=fixture(task); rows,p,roles,reg,lock=f
    c=prepare_queue(*f[1:],task,[{'name':name,'params':{}}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    bundle=bind_replay(a,p,roles,reg)
    columns=p.manifest['source_columns']; ti=columns.index(p.manifest['target'])
    raw=[r[:ti]+r[ti+1:] for r in rows[:5]]; cols=columns[:ti]+columns[ti+1:]
    out,transformed=transform(bundle['payload']['fitted'],cols,raw)
    features=a['payload']['features']; x=[[float(r[out.index(v)]) for v in features] for r in transformed]
    np.testing.assert_array_equal(predict_raw(bundle,cols,raw),predict_transformed(a,x,features,c['pipeline_id']))
    with pytest.raises(ValueError): predict_raw(bundle,columns,rows[:5])
    bundle['payload']['fitted']['payload']['training_rows']+=1
    with pytest.raises(ValueError): predict_raw(bundle,cols,raw)
    reg.invalidate()
    with pytest.raises(ValueError): bind_replay(a,p,roles,reg)


def test_bundle_disk_roundtrip(tmp_path):
    from xtrust.application.final_model import bind_replay, predict_raw, export_bundle, load_bundle
    f=fixture('regression'); rows,p,roles,reg,lock=f
    c=prepare_queue(*f[1:],'regression',[{'name':'ridge','params':{}}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    bundle=bind_replay(a,p,roles,reg)
    path=tmp_path/'bundle.json'; export_bundle(path,bundle)
    loaded=load_bundle(path)
    cols=p.manifest['source_columns']; ti=cols.index(p.manifest['target'])
    raw=[r[:ti]+r[ti+1:] for r in rows[:5]]; cols=cols[:ti]+cols[ti+1:]
    np.testing.assert_array_equal(predict_raw(loaded,cols,raw),predict_raw(bundle,cols,raw))
    with pytest.raises(FileExistsError): export_bundle(path,bundle)
    path.write_text(path.read_text().replace('xtrust-inference-bundle-v1','xtrust-inference-bundle-v2'))
    with pytest.raises(ValueError): load_bundle(path)


def test_artifact_privacy_and_strict_json(tmp_path):
    from xtrust.application.final_model import bind_replay, export_bundle, load_bundle
    f=fixture('classification'); c=prepare_queue(*f[1:],'classification',[{'name':'knn','params':{}}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0,allow_training_data=True)
    bundle=bind_replay(a,*f[1:4]); path=tmp_path/'private.json'
    for export, obj in [(export_final,a),(export_bundle,bundle)]:
        with pytest.raises(ValueError,match='consent'): export(path,obj)
        assert not path.exists()
        export(path,obj,allow_sensitive=True); path.unlink()
    for raw in ['{"payload":{},"payload":{}}','{"payload":NaN}']:
        path.write_text(raw)
        for load in (load_final,load_bundle):
            with pytest.raises(ValueError): load(path)


def test_prediction_csv(tmp_path):
    import csv
    from xtrust.application.final_model import bind_replay, export_bundle, predict_raw
    from xtrust.application.prediction_studio import predict_csv
    f=fixture(); rows,p,roles,reg,lock=f
    c=prepare_queue(*f[1:],'regression',[{'name':'ridge','params':{}}])
    bundle=bind_replay(fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0),p,roles,reg)
    model=tmp_path/'bundle.json'; export_bundle(model,bundle)
    cols=p.manifest['source_columns']; ti=cols.index(p.manifest['target'])
    raw=[r[:ti]+r[ti+1:] for r in rows[:5]]; cols=cols[:ti]+cols[ti+1:]
    source=tmp_path/'input.csv'; output=tmp_path/'output.csv'
    with source.open('w',newline='') as stream:
        csv.writer(stream).writerows([cols,*raw])
    assert predict_csv(model,source,output)==5
    with output.open(encoding='utf-8-sig') as stream:
        result=list(csv.DictReader(stream))
    np.testing.assert_allclose([float(r['prediction']) for r in result],predict_raw(bundle,cols,raw))
    with pytest.raises(FileExistsError): predict_csv(model,source,output)
    source.write_text('wrong\n1\n'); output.unlink()
    with pytest.raises(ValueError): predict_csv(model,source,output)
    assert not output.exists()

@pytest.mark.parametrize('name', ['logistic', 'svm'])
def test_classification_csv_probability_export(name,tmp_path):
    import csv
    from xtrust.application.final_model import bind_replay, export_bundle, predict_raw
    from xtrust.application.prediction_studio import predict_csv
    f=fixture('classification'); rows,p,roles,reg,lock=f
    c=prepare_queue(*f[1:],'classification',[{'name':name,'params':{}}])
    bundle=bind_replay(fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0),p,roles,reg)
    model=tmp_path/'bundle.json'; export_bundle(model,bundle,allow_sensitive=True)
    cols=p.manifest['source_columns']; ti=cols.index(p.manifest['target'])
    raw=[r[:ti]+r[ti+1:] for r in rows[:5]]; cols=cols[:ti]+cols[ti+1:]
    source=tmp_path/'input.csv'; output=tmp_path/'output.csv'
    with source.open('w',newline='') as stream:
        csv.writer(stream).writerows([cols,*raw])
    assert predict_csv(model,source,output)==5
    with output.open(encoding='utf-8-sig') as stream:
        reader=csv.DictReader(stream); result=list(reader); fields=reader.fieldnames
    assert [r['prediction'] for r in result]==predict_raw(bundle,cols,raw).tolist()
    classes=bundle['payload']['model']['payload']['classes']
    if name=='logistic':
        assert fields==['row','prediction']+[f'probability:{c}' for c in classes]
        np.testing.assert_allclose([[float(r[f'probability:{c}']) for c in classes] for r in result],predict_raw(bundle,cols,raw,probabilities=True))
    else:
        assert fields==['row','prediction']
    output.unlink(); source.write_text(','.join(cols)+'\n')
    with pytest.raises(ValueError,match='no data rows'): predict_csv(model,source,output)
    assert not output.exists()

@pytest.mark.parametrize('name,params',[('logistic',{}),('tree',{}),('rf',{'n_estimators':10}),('gboost',{'n_estimators':10}),('hist',{'max_iter':10}),('gnb',{})])
def test_multiclass_csv_roundtrip(name,params,tmp_path):
    import csv
    from types import SimpleNamespace
    from xtrust.science.preprocessing import prepare
    from xtrust.application.preprocessing import plan_validation
    from xtrust.domain.locked_protocol import LockedProtocol
    from xtrust.application.pipeline_registry import PipelineRegistry
    from xtrust.application.final_model import bind_replay, export_bundle, predict_raw
    from xtrust.application.prediction_studio import predict_csv
    rows=[[str(i),str(i%7),str(i%5),str(i%3)] for i in range(120)]
    p=prepare(rows,['x','z','w','y'],'b'*64,3,-1,'stratified',70,15,42,False,[])
    roles=SimpleNamespace(identity='test-roles',dataset_id=p.manifest['source_sha256']); p.manifest['role_identity']=roles.identity
    lock=LockedProtocol.from_prepared(p).with_validation(plan_validation(rows,p,'stratified',3,42))
    reg=PipelineRegistry(); reg.publish(roles.dataset_id,roles.identity,lock.split_id,p.manifest['pipeline_spec']); reg.approve(p,roles)
    f=rows,p,roles,reg,lock
    c=prepare_queue(*f[1:],'classification',[{'name':name,'params':params}])
    a=fit_final(*f,make_receipt(run_queue(*f,c),*f[1:]),0)
    bundle=bind_replay(a,p,roles,reg)
    model=tmp_path/'model.json'; export_bundle(model,bundle)
    cols=['x','z','w']; raw=[r[:3] for r in rows[:12]]
    source=tmp_path/'input.csv'; output=tmp_path/'output.csv'
    with source.open('w',newline='') as stream: csv.writer(stream).writerows([cols,*raw])
    assert predict_csv(model,source,output)==len(raw)
    with output.open(encoding='utf-8-sig') as stream: result=list(csv.DictReader(stream))
    classes=a['payload']['classes']; assert len(classes)==3
    assert [r['prediction'] for r in result]==predict_raw(bundle,cols,raw).tolist()
    probs=np.array([[float(r[f'probability:{v}']) for v in classes] for r in result])
    np.testing.assert_allclose(probs,predict_raw(bundle,cols,raw,probabilities=True))
    np.testing.assert_allclose(probs.sum(axis=1),1)
