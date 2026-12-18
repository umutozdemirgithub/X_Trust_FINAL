import sys
import threading
import time
import pytest
from xtrust.domain.state import State
from xtrust.infrastructure.worker import run


def test_memory_limit(tmp_path):
    result = run(
        [sys.executable, "-c", "import time; a=bytearray(40*1024*1024); time.sleep(5)"],
        4,
        threading.Event(),
        tmp_path / "log",
        memory_limit_bytes=25 * 1024 * 1024,
    )
    assert result.state == State.FAILED and result.reason == "memory_limit"


def test_descendant_timeout(tmp_path):
    marker = tmp_path / "escaped"
    child = f"import time; from pathlib import Path; time.sleep(1.2); Path({str(marker)!r}).touch()"
    parent = f'import subprocess,sys,time; subprocess.Popen([sys.executable,"-c",{child!r}]); time.sleep(5)'
    result = run(
        [sys.executable, "-c", parent], 0.4, threading.Event(), tmp_path / "log"
    )
    assert result.state == State.TIME_LIMIT
    time.sleep(1.3)
    assert not marker.exists()


@pytest.mark.parametrize("timeout", [float("nan"), float("inf"), 0])
def test_invalid_timeout(tmp_path, timeout):
    with pytest.raises(ValueError):
        run([sys.executable], timeout, threading.Event(), tmp_path / "log")
