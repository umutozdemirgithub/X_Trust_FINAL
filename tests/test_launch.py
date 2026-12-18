import subprocess
import sys

from xtrust.infrastructure.launch import _GATE


def test_gate_rejects_missing_token(tmp_path):
    marker = tmp_path / "marker"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            _GATE,
            sys.executable,
            "-S",
            "-c",
            f'open({str(marker)!r}, "w").close()',
        ],
        input=b"",
    )
    assert result.returncode == 125
    assert not marker.exists()


def test_gate_releases_command(tmp_path):
    marker = tmp_path / "marker"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            _GATE,
            sys.executable,
            "-S",
            "-c",
            f'open({str(marker)!r}, "w").close()',
        ],
        input=b"G",
    )
    assert result.returncode == 0
    assert marker.exists()
