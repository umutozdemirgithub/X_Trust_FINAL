import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from wheel_lock import generate
from check_lock import REQUIRED, validate_lock


def test_candidate(tmp_path):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    for name in REQUIRED:
        (wheels / f'{name.replace("-", "_")}-1.0-py3-none-any.whl').write_bytes(
            b"fixture"
        )
    output = tmp_path / "lock"
    generate(wheels, output)
    validate_lock(output)
    with pytest.raises(FileExistsError):
        generate(wheels, output)


def test_missing(tmp_path):
    with pytest.raises(ValueError):
        generate(tmp_path, tmp_path / "lock")
    assert not (tmp_path / "lock").exists()
