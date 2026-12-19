import pytest
from xtrust.application.sequence_training import normalize_ui_features

@pytest.mark.parametrize("values", [[1,2], [1.0,2.0], [1,2.0]])
def test_integral(values):
    result = normalize_ui_features(values, 4)
    assert result == [1,2] and all(type(i) is int for i in result)

@pytest.mark.parametrize("values", [[], [True], [1.5], [float("nan")], [float("inf")], ["1"], [-1], [4], [1,1.0]])
def test_invalid(values):
    with pytest.raises(ValueError):
        normalize_ui_features(values, 4)

from xtrust.application.sequence_training import validate_sequence_roles

def test_distinct_roles():
    validate_sequence_roles(3, [1, 2], 0, -1, 4)

@pytest.mark.parametrize("target,features,time,group", [(3,[0,1],0,-1),(3,[1,3],0,-1),(3,[1,2],0,2),(3,[1,1],0,-1),(3,[1,2],-1,-1),(3,[1,2],0,4)])
def test_invalid_roles(target,features,time,group):
    with pytest.raises(ValueError, match="CNN"):
        validate_sequence_roles(target,features,time,group,4)
