import pytest
from types import SimpleNamespace
from xtrust.application.preprocessing import plan_validation
from xtrust.application.locked_protocol import LockedProtocol

def fixture(temporal=False, grouped=False):
    rows=[[str(i),str(i%2),f'2026-01-{i//24+1:02d}T{i%24:02d}:00',str(i//2)] for i in range(72)]
    m=dict(source_columns=['x','y','time','group'],target='y',group_column='group' if grouped else None,timestamp_column='time' if temporal else None,source_rows=72,source_sha256='a'*64,split_mode='chronological' if temporal else 'random',seed=42,requested_percent=[70,15,15],deduplicate=False,pipeline_spec=[],excluded_features=[2,3] if not grouped else [2])
    p=SimpleNamespace(manifest=m,partitions={k:[(i,[]) for i in v] for k,v in [('train',range(1,49)),('validation',range(49,61)),('test',range(61,73))]})
    return rows,p

@pytest.mark.parametrize('mode',['loo','nested','repeated','monte_carlo','stratified_group','sliding'])
def test_modes(mode):
    r,p=fixture(mode=='sliding',mode=='stratified_group')
    args=(r,p,mode,3,42,2 if mode=='sliding' else -1,1 if mode=='sliding' else 0)
    plan=plan_validation(*args)
    assert plan==plan_validation(*args)
    assert len(plan['folds'])==({'loo':48,'repeated':9}.get(mode,3))
    for f in plan['folds']:
        a,b=set(f['train_ids']),set(f['validation_ids'])
        assert not a&b and a|b<=set(range(1,49))
        if mode=='sliding': assert max(a)+1<min(b)
        if mode=='stratified_group': assert not {r[i-1][3] for i in a}&{r[i-1][3] for i in b}
        for inner in f.get('inner_folds',[]): assert set(inner['train_ids']+inner['validation_ids'])<=a
    if mode=='nested':
        plan['folds'][0]['inner_folds'][0]['train_ids']=[plan['folds'][0]['validation_ids'][0]]
        with pytest.raises(ValueError,match='Inner fold'): LockedProtocol.from_prepared(p).with_validation(plan)

def test_reject_temporal_random():
    r,p=fixture(True)
    with pytest.raises(ValueError,match='Temporal'): plan_validation(r,p,'repeated',3,42)
