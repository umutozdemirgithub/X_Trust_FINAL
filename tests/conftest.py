import json
import subprocess
import pytest
from xtrust.infrastructure.checkpoint import git
from xtrust.infrastructure.integrity import sha256


@pytest.fixture
def checkpoint(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "source.txt").write_text("source")
    git(root, "add", "source.txt")
    git(
        root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    artifact = tmp_path / "artifact.zip"
    artifact.write_bytes(b"fixture")
    manifest = tmp_path / "checkpoint.json"
    record = dict(
        git_sha=git(root, "rev-parse", "HEAD"),
        tree_sha=git(root, "rev-parse", "HEAD^{tree}"),
        artifacts={"artifact.zip": sha256(artifact)},
    )
    manifest.write_text(json.dumps(record))
    return root, manifest, tmp_path, record
