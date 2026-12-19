"""Validate a fully pinned wheel lock before pip's own hash verification."""

import re
import sys
from pathlib import Path

ENTRY = re.compile(
    r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)((?:\s+--hash=sha256:[0-9a-f]{64})+)"
)
REQUIRED = {
    "pyside6",
    "pyside6-addons",
    "pyside6-essentials",
    "shiboken6",
    "psutil",
    "pytest",
    "pyinstaller",
    "ruff",
    "black",
    "mypy",
    "scikit-learn",
    "numpy",
    "scipy",
    "joblib",
    "threadpoolctl",
    "xgboost",
    "lightgbm",
    "catboost",
    "pandas",
    "imbalanced-learn",
    "sklearn-compat",
}


def validate_lock(path: Path) -> None:
    names = set()
    content = path.read_text(encoding="utf-8").replace("\\\n", " ")
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            raise ValueError("Unpinned or unhashed dependency")
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        if name in names:
            raise ValueError("Duplicate dependency")
        names.add(name)
    if REQUIRED - names:
        raise ValueError(f"Missing dependencies: {sorted(REQUIRED - names)}")


if __name__ == "__main__":
    try:
        validate_lock(Path(sys.argv[1]))
    except (OSError, ValueError, IndexError) as exc:
        print(f"LOCK INVALID: {exc}", file=sys.stderr)
        sys.exit(1)
