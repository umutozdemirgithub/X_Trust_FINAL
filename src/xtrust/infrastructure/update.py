"""Fast-forward only, to an explicitly verified checkpoint."""

import argparse
import json
import re
from pathlib import Path
from xtrust.infrastructure.checkpoint import git, validate
from xtrust.infrastructure.integrity import verify


def update(root: Path, manifest: Path, artifacts: Path) -> None:
    record = json.loads(manifest.read_text(encoding="utf-8"))
    target, tree = record["git_sha"], record["tree_sha"]
    if any(not re.fullmatch("[0-9a-f]{40}", x) for x in (target, tree)):
        raise ValueError("Invalid Git identity")
    if not record["artifacts"]:
        raise ValueError("Missing artifacts")
    verify(artifacts, record["artifacts"])
    if git(root, "status", "--porcelain"):
        raise ValueError("Dirty workspace")
    git(root, "fetch", "origin")
    if git(root, "rev-parse", target + "^{tree}") != tree:
        raise ValueError("Tree mismatch")
    git(root, "merge-base", "--is-ancestor", target, "origin/main")
    git(root, "merge-base", "--is-ancestor", "HEAD", target)
    git(root, "merge", "--ff-only", target)
    validate(root, manifest, artifacts)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("artifacts", type=Path)
    a = p.parse_args()
    update(Path.cwd(), a.manifest, a.artifacts)


if __name__ == "__main__":
    main()
