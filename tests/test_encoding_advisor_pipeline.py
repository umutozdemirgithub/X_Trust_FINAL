from xtrust.science.preprocessing import prepare


def make(last='100'):
    rows=[[str(i),str(i*2),str(i%3),str(i)] for i in range(1,11)]
    rows[-1][0]=last
    return prepare(rows,['x','y','category','id'],'0'*64,1,-1,'ordered',60,20,42,False,[{'column':0,'method':'advanced_standard'}],excluded_features=[3],identifier_column=3)


def test_advisor_training_scope():
    a,b=make(),make('9999')
    assert a.manifest['encoding_policies']==b.manifest['encoding_policies']
    for policy in a.manifest['encoding_policies'].values():
        assert policy['scope']=='train_only'
        assert [d['column'] for d in policy['diagnostics']]==['category']
        assert policy['approval_required']
    assert not a.manifest['encoding_policies']['expert']['suggestions']


def test_graphics_training_scope():
    a,b=make(),make('9999')
    assert a.manifest['encoding_graphics']==b.manifest['encoding_graphics']
    graph=next(g for g in a.manifest['encoding_graphics'] if g['column']=='x')
    assert graph['paired']==6
    assert sum(graph['before'])==sum(graph['after'])==6
    assert all(g['column'] not in ('y','id') for g in a.manifest['encoding_graphics'])
