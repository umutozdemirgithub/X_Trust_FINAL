import pytest
from xtrust.infrastructure.integrity import sha256, verify


@pytest.mark.parametrize(
    "name", ["../a", "/a", "C:/a", "a\\b", "./a", "a//b", "a/../b"]
)
def test_nonportable_path(tmp_path, name):
    with pytest.raises(ValueError, match="Invalid path"):
        verify(tmp_path, {name: "0" * 64})


def test_symlink(tmp_path):
    target = tmp_path / "target"
    target.write_text("data")
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(target)
    except OSError:
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(ValueError, match="Invalid path"):
        verify(tmp_path, {"alias": sha256(target)})


def test_empty(tmp_path):
    with pytest.raises(ValueError, match="Missing artifacts"):
        verify(tmp_path, {})


def test_invalid_digest(tmp_path):
    (tmp_path / "a").write_text("data")
    with pytest.raises(ValueError, match="Invalid SHA"):
        verify(tmp_path, {"a": "bad"})
