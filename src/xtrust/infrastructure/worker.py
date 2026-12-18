"""Cooperative process-tree supervision; no shell or inherited stdin."""

import math
import os
import signal
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import psutil
from xtrust.domain.state import State
from xtrust.infrastructure.launch import launch


@dataclass(frozen=True)
class Result:
    state: State
    returncode: int | None
    elapsed: float
    reason: str = ""


def run(
    command: list[str],
    timeout: float,
    cancel: threading.Event,
    log: Path,
    *,
    memory_limit_bytes: int | None = None,
    cpu_budget_seconds: float | None = None,
) -> Result:
    if not math.isfinite(timeout) or timeout <= 0 or not command:
        raise ValueError("Positive finite timeout and command required")
    if memory_limit_bytes is not None and memory_limit_bytes <= 0:
        raise ValueError("Positive memory limit required")
    if cpu_budget_seconds is not None and (
        not math.isfinite(cpu_budget_seconds) or cpu_budget_seconds <= 0
    ):
        raise ValueError("Positive finite CPU budget required")
    start = time.monotonic()
    if cancel.is_set():
        return Result(State.CANCELLED, None, 0)
    with log.open("xb") as output:
        with launch(command, output) as process:
            known: dict[int, psutil.Process] = {}
            cpu_seen: dict[tuple[int, float], float] = {}

            def sample() -> tuple[int, float]:
                try:
                    root = psutil.Process(process.pid)
                    for child in root.children(recursive=True):
                        known[child.pid] = child
                    members = [root, *known.values()]
                except psutil.NoSuchProcess:
                    members = list(known.values())
                total = 0
                for member in members:
                    try:
                        total += member.memory_info().rss
                        if cpu_budget_seconds is not None:
                            times = member.cpu_times()
                            cpu_seen[(member.pid, member.create_time())] = (
                                times.user + times.system
                            )
                    except psutil.NoSuchProcess:
                        pass
                return total, sum(cpu_seen.values())

            def cleanup() -> None:
                if sys.platform != "win32" and os.name == "posix":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                for child in reversed(list(known.values())):
                    try:
                        child.kill()
                    except psutil.NoSuchProcess:
                        pass
                if process.poll() is None:
                    process.kill()
                process.wait()
                psutil.wait_procs(list(known.values()), timeout=0.5)

            try:
                while process.poll() is None:
                    rss, cpu = sample()
                    state, reason = None, ""
                    if cancel.is_set():
                        state, reason = State.CANCELLED, "cancelled"
                    elif time.monotonic() - start >= timeout:
                        state, reason = State.TIME_LIMIT, "timeout"
                    elif memory_limit_bytes is not None and rss > memory_limit_bytes:
                        state, reason = State.FAILED, "memory_limit"
                    elif cpu_budget_seconds is not None and cpu >= cpu_budget_seconds:
                        state, reason = State.FAILED, "cpu_budget"
                    if state is not None:
                        cleanup()
                        return Result(
                            state, process.returncode, time.monotonic() - start, reason
                        )
                    time.sleep(0.02)
                return Result(
                    State.COMPLETE if process.returncode == 0 else State.FAILED,
                    process.returncode,
                    time.monotonic() - start,
                )
            finally:
                cleanup()
