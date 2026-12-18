from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from xtrust.science.data_hub import inspect_csv
from xtrust.application.explorer import Explorer
with TemporaryDirectory() as d:
    p=Path(d)/'large.csv'
    with p.open('w') as f:
        f.write(','.join('c'+str(i) for i in range(10))+'\n')
        for i in range(100000):
            f.write(','.join(str(i+j) for j in range(10))+'\n')
    t=perf_counter(); data=inspect_csv(p,retain_records=True); e=Explorer(data['records'],data['types']); print('Load ms:',round((perf_counter()-t)*1000))
    t=perf_counter(); rows=e.select('99999'); print('Search ms:',round((perf_counter()-t)*1000)); assert rows
    t=perf_counter(); rows=e.select(column=0,ascending=False,secondary=1); print('Sort ms:',round((perf_counter()-t)*1000)); assert rows[0][0]=='99999'
    t=perf_counter(); rows=e.select(column=0,ascending=False,secondary=1)[250:500]; print('Cached page ms:',round((perf_counter()-t)*1000)); assert len(rows)==250
