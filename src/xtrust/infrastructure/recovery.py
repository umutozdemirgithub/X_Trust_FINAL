"""Non-destructive checkout of a verified checkpoint into a new directory."""

import argparse
import json
import re
import subprocess
from pathlib import Path
from xtrust.infrastructure.checkpoint import validate, git
from xtrust.infrastructure.integrity import verify


def restore(remote: str, destination: Path, manifest: Path, artifacts: Path) -> None:
    record = json.loads(manifest.read_text(encoding="utf-8"))
    for key in ("git_sha", "tree_sha"):
        if not re.fullmatch(r"[0-9a-f]{40}", record[key]):
            raise ValueError("Invalid Git identity")
    if not record["artifacts"]:
        raise ValueError("Missing artifacts")
    verify(artifacts, record["artifacts"])
    if destination.exists():
        raise FileExistsError(destination)
    subprocess.run(
        ["git", "clone", "--no-checkout", "--", remote, str(destination)], check=True
    )
    git(destination, "checkout", "--detach", record["git_sha"])
    validate(destination, manifest, artifacts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("remote")
    parser.add_argument("destination", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    restore(args.remote, args.destination, args.manifest, args.artifacts)


if __name__ == "__main__":
    main()
