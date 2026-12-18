import pytest
from xtrust.ui.presentation import MODULES, TEXT, tr, theme


def test_module_inventory():
    assert len(MODULES) == 15
    for i in (0, 1):
        assert len({pair[i] for pair in MODULES}) == 15


def test_translations():
    for key in TEXT:
        assert tr(key, "en") and tr(key, "tr")
    with pytest.raises(ValueError):
        tr("pending", "invalid")


def test_palettes():
    assert "#5EEAD4" in theme(True)
    assert "#087F78" in theme(False)
    assert theme(True) != theme(False)
