import pytest
from xtrust.science.missingness_graphics import paired_graphics
from xtrust.science.preprocessing import prepare


def test_paired_identity_and_common_bins():
    d=paired_graphics([(1,['1']),(2,['']),(3,['99'])],[(2,['2']),(1,['1'])],['x'],['x'],[0])
    assert d['removed_rows']==1 and d['paired_rows']==2
    c=d['columns'][0]; assert c['filled']==1 and c['after_missing']==0
    assert sum(c['histogram']['before'])==1 and sum(c['histogram']['after'])==2
    assert d['matrix']['before']==[[1],[0]]


def test_invalid_identity():
    with pytest.raises(ValueError): paired_graphics([(1,[''])],[(2,['1'])],['x'],['x'],[0])


def test_training_only():
    rows=[(str(i),'' if i%2 else str(i),str(i)) for i in range(1,13)]
    d=prepare(rows,['id','x','y'],'0'*64,2,-1,'ordered',50,25,42,False,[{'column':1,'method':'median'}])
    chart=d.manifest['missingness_graphics']; assert chart['paired_rows']==len(d.partitions['train'])
    assert all(c['column']!='y' for c in chart['columns'])
    assert chart['columns'][1]['after_missing']==0


def test_distribution_and_correlation():
    a=[(1,['1','2']),(2,['2','4']),(3,['3','6']),(4,['','8'])]
    b=a[:3]+[(4,['2','8'])]
    d=paired_graphics(a,b,['x','z'],['x','z'],[0,1])
    assert d['columns'][0]['variance_ratio']==pytest.approx(2/3)
    assert len(d['columns'][0]['kde']['grid'])==64
    c=d['correlations'][0]; assert c['before']==pytest.approx(1) and c['before_n']==3 and c['after_n']==4 and c['delta']<0


def test_constant_distribution():
    from xtrust.science.missingness_graphics import distribution_details
    d=distribution_details([1,1],[1,1,1]); assert d['kde'] is None and d['variance_ratio'] is None


def test_uncertainty():
    from xtrust.science.missingness_graphics import imputation_uncertainty
    a=[[1,float('nan')],[2,3]]; b=[[[1,2],[2,3]],[[1,4],[2,3]]]
    d=imputation_uncertainty(a,b); assert d['columns'][1]['mean_between_chain_sd']==pytest.approx(2**.5)
    b[0][0][0]=9
    with pytest.raises(ValueError): imputation_uncertainty(a,b)
