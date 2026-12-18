import json
import subprocess
import pytest
from xtrust.infrastructure.checkpoint import git
from xtrust.infrastructure.integrity import sha256
from xtrust.infrastructure.update import update


def setup(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-b", "main")
    git(origin, "config", "user.email", "test@example.invalid")
    git(origin, "config", "user.name", "Test")
    (origin / "a").write_text("one")
    git(origin, "add", ".")
    git(origin, "commit", "-m", "one")
    local = tmp_path / "local"
    subprocess.run(["git", "clone", str(origin), str(local)], check=True)
    (origin / "a").write_text("two")
    git(origin, "commit", "-am", "two")
    artifact = tmp_path / "artifact"
    artifact.write_text("evidence")
    manifest = tmp_path / "checkpoint.json"
    manifest.write_text(
        json.dumps(
            dict(
                git_sha=git(origin, "rev-parse", "HEAD"),
                tree_sha=git(origin, "rev-parse", "HEAD^{tree}"),
                artifacts={"artifact": sha256(artifact)},
            )
        )
    )
    return local, manifest


def test_update(tmp_path):
    local, manifest = setup(tmp_path)
    update(local, manifest, tmp_path)
    assert (local / "a").read_text() == "two"


def test_dirty(tmp_path):
    local, manifest = setup(tmp_path)
    (local / "a").write_text("local edit")
    with pytest.raises(ValueError, match="Dirty"):
        update(local, manifest, tmp_path)
    assert (local / "a").read_text() == "local edit"


def test_bad_tree(tmp_path):
    local, manifest = setup(tmp_path)
    record = json.loads(manifest.read_text())
    record["tree_sha"] = "0" * 40
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="Tree mismatch"):
        update(local, manifest, tmp_path)
    assert (local / "a").read_text() == "one"
