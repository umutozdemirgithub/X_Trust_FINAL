import pytest
from test_model_training import load
from xtrust.application.comparison import compare

def test_shared_folds():
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE','R²','fit_ms'],'kfold',3,42,0)
    assert len(r['rows'])==2
    assert list(r['rows'][0]['values'])==['MAE','R²','fit_ms']
    assert all(not e['outer_test_used'] for e in r['experiments'])
    assert r['rows'][0]['fold_sd']['MAE'] is not None

@pytest.mark.parametrize('mode,metrics',[('test',['MAE']),('holdout',[]),('holdout',['Accuracy'])])
def test_invalid(mode,metrics):
    rows,p=load('regression')
    with pytest.raises(ValueError):compare(rows,p,'regression',[{'name':'linear'}],metrics,mode,3,42,0)

def test_leaderboard_direction_and_missing():
    from xtrust.application.comparison import leaderboard
    r={'metrics':['MAE','R²'],'rows':[{'model':'a','values':{'MAE':2,'R²':.9}},{'model':'b','values':{'MAE':1,'R²':.8}},{'model':'c','values':{'MAE':None,'R²':None}}]}
    assert [x['model'] for x in leaderboard(r,'MAE')]==['b','a','c']
    assert [x['model'] for x in leaderboard(r,'R²')]==['a','b','c']
    with pytest.raises(ValueError): leaderboard(r,'MSE')

def test_progress_and_cancellation():
    rows,p=load('regression')
    models=[{'name':'linear'},{'name':'ridge'}]
    events=[]
    compare(rows,p,'regression',models,['MAE'],'kfold',3,42,0,progress=lambda *x:events.append(x))
    assert events==[(0,2,'linear'),(1,2,'ridge'),(2,2,'')]
    events.clear()
    with pytest.raises(ValueError,match='cancelled'):
        compare(rows,p,'regression',models,['MAE'],'kfold',3,42,0,progress=lambda *x:events.append(x),cancelled=lambda:bool(events))
    assert events==[(0,2,'linear')]

def test_paired_fold_descriptions():
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE','fit_ms'],'kfold',3,42,0)
    stats=r['statistics']
    for metric in r['metrics']:
        assert all(s['n']==3 and len(s['five_number'])==5 for s in stats['distributions'][metric])
        pair=stats['paired'][metric][0]
        assert pair['n']==3==pair['wins_a']+pair['wins_b']+pair['ties']
    assert 'no significance claim' in stats['interpretation']

def test_comparison_exports(tmp_path):
    import csv, json
    from xtrust.application.comparison_export import export_comparison
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE'],'kfold',3,42,0)
    export_comparison(r,tmp_path/'r.json')
    assert json.loads((tmp_path/'r.json').read_text())['statistics']==r['statistics']
    export_comparison(r,tmp_path/'r.csv')
    with (tmp_path/'r.csv').open(encoding='utf-8-sig') as f: data=list(csv.reader(f))
    assert len(data)==3 and len(data[0])==4
    with pytest.raises(ValueError): export_comparison({},tmp_path/'bad.json')


def test_radar_direction_ties_missing():
    from xtrust.application.comparison_statistics import radar_scores
    r={'metrics':['MAE','R²','tie'],'rows':[{'model':'a','values':{'MAE':1,'R²':.8,'tie':2}},{'model':'b','values':{'MAE':3,'R²':.9,'tie':2}},{'model':'c','values':{}}]}
    assert [x['scores'] for x in radar_scores(r, {'MAE'})]==[[1.,0.,.5],[0.,1.,.5],[None,None,None]]


def test_arena_comparison_preserves_experiment_identity():
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE','RMSE','R²'],'kfold',3,42,0)
    a,b=r['experiments']
    assert a['id'] != b['id']
    assert a['source_sha256']==b['source_sha256']
    assert [(f['train_ids'],f['evaluation_ids']) for f in a['folds']]==[(f['train_ids'],f['evaluation_ids']) for f in b['folds']]
    assert all(len(x['scores'])==3 for x in r['radar'])


def test_xlsx_export(tmp_path):
    from xtrust.application.comparison_export import export_comparison
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'},{'name':'ridge'}],['MAE'],'kfold',3,42,0)
    path=tmp_path/'r.xlsx'
    export_comparison(r,path)
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with ZipFile(path) as z:
        assert z.testzip() is None
        book=ET.fromstring(z.read('xl/workbook.xml'))
        assert [x.attrib['name'] for x in book.findall('.//s:sheet',ns)]==['Summary','Folds','Protocol']
        summary=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        assert float(summary.findall('.//s:row',ns)[1].findall('s:c',ns)[1].find('s:v',ns).text)==r['rows'][0]['values']['MAE']
        folds=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
        assert len(folds.findall('.//s:row',ns))==7


def test_timing_fold_summary():
    import statistics
    rows,p=load('regression')
    r=compare(rows,p,'regression',[{'name':'linear'}],['fit_ms','predict_ms'],'kfold',3,42,0)
    for metric in r['metrics']:
        values=[f[metric] for f in r['experiments'][0]['folds']]
        assert r['rows'][0]['fold_mean'][metric]==statistics.mean(values)
        assert r['rows'][0]['fold_sd'][metric]==statistics.stdev(values)
