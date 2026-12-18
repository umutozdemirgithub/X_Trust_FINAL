import pytest
from xtrust.domain.state import State
from xtrust.ui.presentation import state_text, tr


@pytest.mark.parametrize("state", list(State))
def test_state_translation(state):
    assert state_text(state, "en") == state.value
    assert state_text(state, "tr") != state.value


def test_invalid_language():
    with pytest.raises(ValueError):
        state_text(State.READY, "xx")


def test_diagnostics_messages():
    for key in ("diagnostics", "unavailable", "cancelling"):
        assert tr(key, "en") != tr(key, "tr")
