import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location(
    "check_lock", Path(__file__).resolve().parents[1] / "scripts/check_lock.py"
)
lock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lock)


def test_valid_syntax(tmp_path):
    p = tmp_path / "lock.txt"
    p.write_text(
        "\n".join(f"{name}==1.0 --hash=sha256:" + "a" * 64 for name in lock.REQUIRED)
    )
    lock.validate_lock(p)


@pytest.mark.parametrize(
    "line",
    [
        "pytest>=1",
        "pytest==1",
        "--extra-index-url https://example.org",
        "pytest==1 --hash=sha256:abc",
        "",
    ],
)
def test_invalid_lock(tmp_path, line):
    p = tmp_path / "lock.txt"
    p.write_text(line)
    with pytest.raises(ValueError):
        lock.validate_lock(p)
