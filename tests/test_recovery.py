import pytest
from test_checkpoint import checkpoint
from xtrust.infrastructure.recovery import restore
from xtrust.infrastructure.checkpoint import git


def test_restore(checkpoint):
    root, manifest, artifacts, record = checkpoint
    dest = artifacts / 'restored'
    restore(str(root), dest, manifest, artifacts)
    assert git(dest, 'rev-parse', 'HEAD') == record['git_sha']


def test_existing(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    with pytest.raises(FileExistsError):
        restore(str(root), root, manifest, artifacts)


def test_tampered_before_clone(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    (artifacts / 'artifact.zip').write_bytes(b'bad')
    dest = artifacts / 'restored'
    with pytest.raises(ValueError):
        restore(str(root), dest, manifest, artifacts)
    assert not dest.exists()
