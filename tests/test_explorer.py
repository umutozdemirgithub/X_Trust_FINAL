from xtrust.application.explorer import Explorer
from xtrust.science.data_hub import inspect_csv

def test_full_snapshot(tmp_path):
    p = tmp_path / 'data.csv'
    p.write_text('id,name\n' + ''.join(f'{i},row{i}\n' for i in range(150)) + '149,row149\n151,\n')
    data = inspect_csv(p, retain_records=True)
    e = Explorer(data['records'], data['types'])
    assert len(data['preview']) == 100
    assert len(e.select('row149')) == 2
    assert len(e.select(quality=2)) == 2
    assert len(e.select(quality=1)) == 1
    assert e.select(column=0, ascending=False)[0][0] == '151'
    assert len(e.select(field=1, term='row149')) == 2
    assert '149,row149' in e.csv_text(data['columns'], e.select('row149'))
    assert data['rows'] == 152
    assert 'records' not in inspect_csv(p)

def test_secondary_and_cache():
    e = Explorer([('a','2'),('a','1'),('b','0')], ['text','numeric'])
    expected = [('a','1'),('a','2'),('b','0')]
    assert e.select(column=0, secondary=1) == expected
    e.select(column=0, secondary=1).clear()
    assert e.select(column=0, secondary=1) == expected
    assert e.select(column=0, secondary=1, secondary_ascending=False)[0] == ('a','2')
