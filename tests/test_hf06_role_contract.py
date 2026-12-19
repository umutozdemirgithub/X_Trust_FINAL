from dataclasses import replace
import pytest
from xtrust.application.data_roles import DataRoles


def roles():
    return DataRoles('dataset', ('y','x','t','g','id','skip'), 0, (1,), 2, 3, 4, (5,))


def test_identity():
    assert roles().identity == roles().identity
    assert roles().identity != replace(roles(), dataset_id='other').identity


@pytest.mark.parametrize('changes', [{'target':1}, {'features':()}, {'timestamp':-2}, {'excluded':()}, {'group':2}, {'features':(True,)}, {'features':[1]}, {'target':-1}])
def test_invalid(changes):
    with pytest.raises(ValueError):
        replace(roles(), **changes)
