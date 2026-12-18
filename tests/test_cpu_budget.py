import sys
import threading
import pytest
from xtrust.infrastructure.worker import run
from xtrust.domain.state import State


@pytest.mark.parametrize("budget", [0, -1, float("nan"), float("inf")])
def test_invalid_budget(tmp_path, budget):
    with pytest.raises(ValueError):
        run(
            [sys.executable],
            3,
            threading.Event(),
            tmp_path / "log",
            cpu_budget_seconds=budget,
        )


def test_busy_budget(tmp_path):
    result = run(
        [sys.executable, "-S", "-c", "while True: pass"],
        8,
        threading.Event(),
        tmp_path / "log",
        cpu_budget_seconds=0.15,
    )
    assert result.state == State.FAILED and result.reason == "cpu_budget"


def test_sleep_budget(tmp_path):
    result = run(
        [sys.executable, "-S", "-c", "import time; time.sleep(.4)"],
        3,
        threading.Event(),
        tmp_path / "log",
        cpu_budget_seconds=1.0,
    )
    assert result.state == State.COMPLETE
