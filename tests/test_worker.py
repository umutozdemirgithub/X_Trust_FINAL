import sys
import threading
import pytest
from xtrust.infrastructure.worker import run
from xtrust.domain.state import State


@pytest.mark.parametrize("code,expected", [(0, State.COMPLETE), (3, State.FAILED)])
def test_exit(tmp_path, code, expected):
    assert (
        run(
            [sys.executable, "-c", f"raise SystemExit({code})"],
            5,
            threading.Event(),
            tmp_path / "log",
        ).state
        == expected
    )


def test_timeout(tmp_path):
    assert (
        run(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            0.1,
            threading.Event(),
            tmp_path / "log",
        ).state
        == State.TIME_LIMIT
    )


def test_cancel(tmp_path):
    event = threading.Event()
    timer = threading.Timer(0.1, event.set)
    timer.start()
    try:
        assert (
            run(
                [sys.executable, "-c", "import time; time.sleep(10)"],
                5,
                event,
                tmp_path / "log",
            ).state
            == State.CANCELLED
        )
    finally:
        timer.cancel()
