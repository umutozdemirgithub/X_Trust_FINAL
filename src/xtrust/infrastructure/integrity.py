"""Strict portable artifact paths and SHA-256 verification."""

import hashlib
import re
from pathlib import Path, PurePosixPath


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def safe_file(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError(f"Invalid path: {name}")
    parts = name.split("/")
    if any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in parts):
        raise ValueError(f"Invalid path: {name}")
    if PurePosixPath(name).is_absolute():
        raise ValueError(f"Invalid path: {name}")
    path = root.resolve()
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Invalid path: {name}")
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Invalid path: {name}")
    return path


def verify(root: Path, entries: dict[str, str]) -> None:
    if not isinstance(entries, dict) or not entries:
        raise ValueError("Missing artifacts")
    seen = set()
    for name, expected in entries.items():
        path = safe_file(root, name)
        if name.casefold() in seen:
            raise ValueError("Duplicate portable path")
        seen.add(name.casefold())
        if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
            raise ValueError("Invalid SHA-256")
        if sha256(path) != expected:
            raise ValueError(f"Hash mismatch: {name}")


def verify_inventory(
    root: Path, entries: dict[str, str], *, excluded: tuple[str, ...] = ()
) -> None:
    """Verify an isolated source directory, including unexpected files."""
    verify(root, entries)
    actual = set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError(f"Symbolic link: {name}")
        if path.is_file() and name not in excluded:
            safe_file(root, name)
            actual.add(name)
        elif not path.is_file() and not path.is_dir():
            raise ValueError(f"Unsupported entry: {name}")
    if actual != set(entries):
        raise ValueError(
            f"Inventory mismatch: extra={sorted(actual-set(entries))}, missing={sorted(set(entries)-actual)}"
        )
