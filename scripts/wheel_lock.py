"""Generate a candidate lock from an isolated, resolved wheelhouse."""

import hashlib
import re
import sys
from pathlib import Path
from check_lock import validate_lock


def generate(wheelhouse: Path, output: Path) -> None:
    entries = {}
    for wheel in sorted(wheelhouse.iterdir()):
        if not wheel.is_file() or wheel.is_symlink() or wheel.suffix != ".whl":
            raise ValueError("Wheelhouse must contain only regular wheels")
        parts = wheel.stem.split("-")
        if len(parts) not in (5, 6):
            raise ValueError(f"Invalid wheel filename: {wheel.name}")
        name = re.sub(r"[-_.]+", "-", parts[0]).lower()
        if name in entries:
            raise ValueError(f"Multiple wheels for {name}")
        with wheel.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        entries[name] = f"{name}=={parts[1]} --hash=sha256:{digest}"
    temporary = output.with_suffix(".candidate.tmp")
    stream = temporary.open("x", encoding="utf-8")
    try:
        with stream:
            stream.write("\n".join(entries[k] for k in sorted(entries)) + "\n")
        validate_lock(temporary)
        if output.exists():
            raise FileExistsError(output)
        temporary.rename(output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
