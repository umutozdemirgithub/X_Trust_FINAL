"""Verify source and artifact identity before allowing recovery."""

import json
import re
import subprocess
from pathlib import Path
from xtrust.infrastructure.integrity import sha256, verify, safe_file


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def validate(root: Path, manifest: Path, artifacts: Path) -> None:
    record = json.loads(manifest.read_text(encoding="utf-8"))
    for key in ("git_sha", "tree_sha"):
        if not re.fullmatch(r"[0-9a-f]{40}", record[key]):
            raise ValueError("Invalid Git identity")
    if git(root, "status", "--porcelain"):
        raise ValueError("Dirty workspace")
    if git(root, "rev-parse", "HEAD") != record["git_sha"]:
        raise ValueError("Commit mismatch")
    if git(root, "rev-parse", "HEAD^{tree}") != record["tree_sha"]:
        raise ValueError("Tree mismatch")
    entries = record["artifacts"]
    if not isinstance(entries, dict) or not entries:
        raise ValueError("Missing artifacts")
    verify(artifacts, entries)


def inventory(root: Path, names: list[str]) -> dict[str, str]:
    result = {}
    seen = set()
    for name in sorted(names):
        path = safe_file(root, name)
        if name.casefold() in seen:
            raise ValueError("Duplicate portable path")
        seen.add(name.casefold())
        result[name] = sha256(path)
    return result
