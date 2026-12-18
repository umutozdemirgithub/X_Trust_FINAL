import pytest
from xtrust.infrastructure.sync import reconcile


def remote_record(record):
    return dict(
        git_sha=record["git_sha"],
        tree_sha=record["tree_sha"],
        artifacts={
            "artifact.zip": {
                "drive_id": "fixture-id",
                "sha256": record["artifacts"]["artifact.zip"],
                "size": 7,
            }
        },
    )


def test_match(checkpoint):
    root, manifest, artifacts, record = checkpoint
    assert (
        reconcile(root, manifest, artifacts, remote_record(record))["acceptance"]
        == "NOT_EVALUATED"
    )


@pytest.mark.parametrize(
    "field,value", [("git_sha", "bad"), ("tree_sha", "bad"), ("artifacts", {})]
)
def test_remote_identity(checkpoint, field, value):
    root, manifest, artifacts, record = checkpoint
    remote = remote_record(record)
    remote[field] = value
    with pytest.raises(ValueError):
        reconcile(root, manifest, artifacts, remote)


@pytest.mark.parametrize(
    "field,value", [("sha256", "bad"), ("size", 0), ("drive_id", "")]
)
def test_remote_artifact(checkpoint, field, value):
    root, manifest, artifacts, record = checkpoint
    remote = remote_record(record)
    remote["artifacts"]["artifact.zip"][field] = value
    with pytest.raises(ValueError):
        reconcile(root, manifest, artifacts, remote)
