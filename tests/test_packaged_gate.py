import json
import subprocess
import sys
from pathlib import Path

import pytest
from xtrust.infrastructure.launch import gate_command

ENTRY = Path(__file__).resolve().parents[1] / "src/xtrust/infrastructure/gate_entry.py"


@pytest.mark.parametrize("token,expected", [(b"", 125), (b"X", 125), (b"G", 0)])
def test_helper_gate(tmp_path, token, expected):
    marker = tmp_path / "marker"
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            str(ENTRY),
            "--gate",
            sys.executable,
            "-S",
            "-c",
            f'open({str(marker)!r}, "w").close()',
        ],
        input=token,
    )
    assert result.returncode == expected
    assert marker.exists() == (expected == 0)


def test_helper_diagnostics():
    result = subprocess.check_output(
        [sys.executable, "-S", str(ENTRY), "--diagnostics-worker"]
    )
    assert json.loads(result)["python"]


def test_frozen_missing_helper(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "XTrust.exe"))
    with pytest.raises(RuntimeError):
        gate_command(["command"])
    (tmp_path / "XTrustGate.exe").touch()
    assert gate_command(["command"]) == [
        str(tmp_path / "XTrustGate.exe"),
        "--gate",
        "command",
    ]
