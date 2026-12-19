import pytest
from xtrust.science.target_analysis import target_summary, group_inference, fdr_bh

def test_summary():
    rows=[[1,'a'],[3,'a'],[None,'b']]
    assert target_summary(rows,0,'regression')['mean']==2
    assert target_summary(rows,1,'classification')['imbalance_ratio']==2

def test_groups():
    rows=[[x,'a'] for x in range(10)]+[[x,'b'] for x in range(20,30)]
    r=group_inference(rows,0,1)
    assert set(r['tests'])=={'anova','kruskal','welch','mann_whitney'}
    assert r['cohen_d']<0 and r['eta_squared']>.8
    assert all(v['p']<.01 for v in r['tests'].values())

def test_degenerate():
    assert not group_inference([[1,'a'],[1,'a'],[1,'b'],[1,'b']],0,1)['tests']
    assert target_summary([[None]],0,'regression')['mean'] is None

def test_fdr():
    assert fdr_bh([.04,.01,.03])==pytest.approx([.04,.03,.04])
    with pytest.raises(ValueError): fdr_bh([float('nan')])
