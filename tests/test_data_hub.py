import hashlib
import pytest
from xtrust.science.data_hub import inspect_csv


def test_profile(tmp_path):
    p = tmp_path / 'Türkçe.csv'
    raw = 'a;b\n1;ç\n1;ç\n;d\n'.encode('utf-8-sig')
    p.write_bytes(raw)
    d = inspect_csv(p)
    assert d['rows'] == 3 and d['duplicates'] == 1
    assert d['missing'] == [1,0] and d['types'] == ['numeric','text']
    assert d['sha256'] == hashlib.sha256(raw).hexdigest()
    assert p.read_bytes() == raw


@pytest.mark.parametrize('raw', [b'', b'a,a\n1,2', b'a,b\n1,2\n3', b'a\n', b'a\n\x00'])
def test_invalid(tmp_path, raw):
    p = tmp_path / 'bad.csv'
    p.write_bytes(raw)
    with pytest.raises(ValueError):
        inspect_csv(p)


def test_budget(tmp_path):
    p = tmp_path / 'big.csv'
    p.write_bytes(b'a\n1234')
    with pytest.raises(ValueError):
        inspect_csv(p, limit=3)


def test_cancel_timeout_progress(tmp_path):
    p = tmp_path / 'data.csv'
    p.write_text('a,b\n' + '1,2\n'*300)
    with pytest.raises(InterruptedError):
        inspect_csv(p, cancelled=lambda: True)
    with pytest.raises(TimeoutError):
        inspect_csv(p, timeout=0)
    values = []
    inspect_csv(p, progress=values.append)
    assert values == sorted(values) and values[-1] == 100
