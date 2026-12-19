import pytest
from xtrust.science.hampel import CausalHampel


def test_frozen_holdout():
    model = CausalHampel.fit([1,2,3,4,5,6,7])
    flags, rules, state = model.evaluate([100,4,None])
    assert flags == (True,False,None)
    assert rules[0] == rules[1] == rules[2]
    assert state == model


def test_causal_prefix_and_chunk_equivalence():
    model = CausalHampel.fit([1,2,3,4,5,6,7])
    a, r, state = model.evaluate([8,100], update_history=True)
    b, s, end = state.evaluate([9,10], update_history=True)
    c, t, final = model.evaluate([8,100,9,10], update_history=True)
    assert a+b == c and r+s == t and end == final
    assert a == model.evaluate([8,100,-999], update_history=True)[0][:2]
    assert model.history == (1,2,3,4,5,6,7)


def test_missing_and_degenerate_history():
    assert CausalHampel.fit([1]*7).evaluate([100])[0] == (None,)
    assert CausalHampel.fit([1,None,2]).evaluate([100])[0] == (None,)
    model = CausalHampel.fit([1,2,3,4], window=4)
    assert model.evaluate([None,100], update_history=True)[0] == (None,None)


@pytest.mark.parametrize('kwargs',[{'window':3},{'window':4.5},{'threshold':0},{'threshold':float('nan')}])
def test_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        CausalHampel.fit([1,2,3,4], **kwargs)
