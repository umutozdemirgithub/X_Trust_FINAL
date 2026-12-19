from xtrust.science.preprocessing import prepare

def test_advisor_role_isolation():
    columns=['x','id','excluded','y']
    rows=[[str(i) if i!=1 else '',str(i) if i!=1 else '',str(i) if i!=1 else '',str(i*2)] for i in range(12)]
    m=prepare(rows,columns,'a'*64,3,-1,'ordered',50,25,42,False,[],excluded_features=[1,2],identifier_column=1).manifest
    assert [v['column'] for v in m['advisor_train_only']]==['x']
    for policy in m['imputation_policies'].values():
        assert all(v['column']=='x' for v in policy['suggestions']+policy['reviews'])
    assert not m['imputation_policies']['expert']['suggestions']
