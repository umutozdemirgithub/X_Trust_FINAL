import sys
import pytest
from xtrust.application.tasks import TaskController
from xtrust.domain.state import State


def test_task_success(tmp_path):
    controller = TaskController()
    try:
        future = controller.start(
            [sys.executable, "-c", "print(42)"], 5, tmp_path / "log"
        )
        assert future.result(6).state == State.COMPLETE
        assert not controller.cancel()
    finally:
        controller.close()


def test_task_exclusion_cancel(tmp_path):
    controller = TaskController()
    try:
        future = controller.start(
            [sys.executable, "-c", "import time; time.sleep(10)"], 15, tmp_path / "log"
        )
        with pytest.raises(RuntimeError):
            controller.start([sys.executable], 1, tmp_path / "other")
        assert controller.cancel()
        assert future.result(5).state == State.CANCELLED
    finally:
        controller.close()


def test_closed(tmp_path):
    controller = TaskController()
    controller.close()
    with pytest.raises(RuntimeError):
        controller.start([sys.executable], 1, tmp_path / "log")


def test_failure_visible(tmp_path):
    controller = TaskController()
    try:
        future = controller.start([str(tmp_path / "nonexistent")], 2, tmp_path / "log")
        with pytest.raises(FileNotFoundError):
            future.result(5)
    finally:
        controller.close()
