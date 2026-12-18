import json
import pytest
from xtrust.infrastructure.checkpoint import validate, inventory
from xtrust.infrastructure.integrity import sha256


def test_valid(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    validate(root, manifest, artifacts)
    assert inventory(root, ["source.txt"]) == {
        "source.txt": sha256(root / "source.txt")
    }


@pytest.mark.parametrize("key", ["git_sha", "tree_sha"])
def test_identity(checkpoint, key):
    root, manifest, artifacts, record = checkpoint
    record[key] = "0" * 40
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="mismatch"):
        validate(root, manifest, artifacts)


def test_dirty(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    (root / "source.txt").write_text("changed")
    with pytest.raises(ValueError, match="Dirty"):
        validate(root, manifest, artifacts)


def test_tamper(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    (artifacts / "artifact.zip").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Hash mismatch"):
        validate(root, manifest, artifacts)
