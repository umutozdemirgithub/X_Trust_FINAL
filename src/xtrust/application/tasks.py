"""Single active task controller, independent of presentation frameworks."""

from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock
from xtrust.infrastructure.worker import Result, run


class TaskController:
    def __init__(self) -> None:
        self._lock = Lock()
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._future: Future[Result] | None = None
        self._cancel = Event()
        self._closed = False

    def start(
        self,
        command: list[str],
        timeout: float,
        log: Path,
        *,
        memory_limit_bytes: int | None = None,
        cpu_budget_seconds: float | None = None,
    ) -> Future[Result]:
        if not command or timeout <= 0:
            raise ValueError("Invalid task parameters")
        with self._lock:
            if self._closed:
                raise RuntimeError("Controller closed")
            if self._future is not None and not self._future.done():
                raise RuntimeError("Task already active")
            self._cancel = Event()
            self._future = self._executor.submit(
                run,
                list(command),
                timeout,
                self._cancel,
                log,
                memory_limit_bytes=memory_limit_bytes,
                cpu_budget_seconds=cpu_budget_seconds,
            )
            return self._future

    def cancel(self) -> bool:
        with self._lock:
            if self._future is None or self._future.done():
                return False
            self._cancel.set()
            return True

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._cancel.set()
        self._executor.shutdown(wait=True)
