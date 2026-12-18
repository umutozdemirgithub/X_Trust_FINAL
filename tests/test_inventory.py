import pytest
from xtrust.infrastructure.integrity import sha256, verify_inventory
from xtrust.infrastructure.checkpoint import inventory


def test_exact(tmp_path):
    (tmp_path / "a").write_text("a")
    verify_inventory(tmp_path, {"a": sha256(tmp_path / "a")})


def test_extra(tmp_path):
    (tmp_path / "a").write_text("a")
    (tmp_path / "extra").write_text("extra")
    with pytest.raises(ValueError, match="Inventory mismatch"):
        verify_inventory(tmp_path, {"a": sha256(tmp_path / "a")})


def test_missing(tmp_path):
    with pytest.raises(ValueError):
        verify_inventory(tmp_path, {"a": "0" * 64})


def test_excluded_manifest(tmp_path):
    (tmp_path / "a").write_text("a")
    (tmp_path / "manifest").write_text("{}")
    verify_inventory(tmp_path, {"a": sha256(tmp_path / "a")}, excluded=("manifest",))


def test_duplicate(tmp_path):
    (tmp_path / "a").write_text("a")
    with pytest.raises(ValueError, match="Duplicate"):
        inventory(tmp_path, ["a", "a"])


def test_traversal(tmp_path):
    (tmp_path / "a").write_text("a")
    with pytest.raises(ValueError):
        inventory(tmp_path, ["./a"])
