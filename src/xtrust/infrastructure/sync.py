"""Reconcile independently retrieved remote identities; never accept a release."""

from pathlib import Path
from xtrust.infrastructure.checkpoint import validate
from xtrust.infrastructure.integrity import sha256
import json


def reconcile(root: Path, manifest: Path, artifacts: Path, remote: dict) -> dict:
    validate(root, manifest, artifacts)
    record = json.loads(manifest.read_text(encoding="utf-8"))
    if (
        remote.get("git_sha") != record["git_sha"]
        or remote.get("tree_sha") != record["tree_sha"]
    ):
        raise ValueError("Remote Git identity mismatch")
    entries = remote.get("artifacts", {})
    if set(entries) != set(record["artifacts"]):
        raise ValueError("Remote artifact inventory mismatch")
    ids = set()
    for name, digest in record["artifacts"].items():
        entry = entries[name]
        identifier = entry.get("drive_id")
        if (
            not isinstance(identifier, str)
            or not identifier.strip()
            or identifier in ids
        ):
            raise ValueError("Invalid remote artifact ID")
        ids.add(identifier)
        if (
            entry.get("sha256") != digest
            or entry.get("size") != (artifacts / name).stat().st_size
        ):
            raise ValueError("Remote artifact mismatch")
    return {
        "sync_status": "IDENTITIES_MATCH",
        "acceptance": "NOT_EVALUATED",
        "git_sha": record["git_sha"],
        "tree_sha": record["tree_sha"],
        "manifest_sha256": sha256(manifest),
    }
