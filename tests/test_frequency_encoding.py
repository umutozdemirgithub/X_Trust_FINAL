import json
import pytest
from xtrust.science.frequency_encoding import fit_frequency


def test_count():
    e = fit_frequency(['a','a','b'], 'count')
    assert e.transform(['a','b','c',None]) == ((2,'known'),(1,'known'),(0,'unknown'),(0,'missing'))


def test_frequency_frozen():
    e = fit_frequency(['a','a','b',None])
    assert e.transform(['a']*20)[0] == (0.5,'known')
    assert e.transform([None,'b']) == ((0.25,'missing'),(0.25,'known'))


def test_rare_pool():
    e = fit_frequency(['a','a','a','b','c',None], 'count', min_count=2)
    assert e.transform(['b','c','d',None]) == ((2,'rare'),(2,'rare'),(0,'unknown'),(1,'missing'))


def test_determinism():
    assert fit_frequency(['a',None,'b']).provenance() == fit_frequency(['b','a',None]).provenance()
    json.dumps(fit_frequency(['a',None]).provenance(), allow_nan=False)


@pytest.mark.parametrize('values,kwargs', [([],{}),(['a'],{'min_count':0}),(['a'],{'min_count':True}),(['a'],{'method':'bad'}),([1],{}),(['a'*257],{})])
def test_invalid(values,kwargs):
    with pytest.raises(ValueError):
        fit_frequency(values, **kwargs)
