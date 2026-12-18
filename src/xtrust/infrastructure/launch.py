"""Gate application commands until Windows job assignment succeeds."""

import os
import subprocess
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path

from xtrust.infrastructure.windows_job import WindowsJob

_GATE = "import sys,subprocess; token=sys.stdin.buffer.read(1); sys.exit(subprocess.call(sys.argv[1:],stdin=subprocess.DEVNULL) if token==b'G' else 125)"


def packaged_helper() -> Path:
    helper = Path(sys.executable).resolve().parent / "XTrustGate.exe"
    if not helper.is_file():
        raise RuntimeError("Packaged gate helper missing")
    return helper


def gate_command(command: list[str]) -> list[str]:
    if getattr(sys, "frozen", False):
        return [str(packaged_helper()), "--gate", *command]
    return [sys.executable, "-I", "-S", "-c", _GATE, *command]


@contextmanager
def launch(command, output):
    executable = shutil.which(command[0])
    if executable is None:
        raise FileNotFoundError(command[0])
    command = [executable, *command[1:]]
    if os.name != "nt":
        with subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            shell=False,
            start_new_session=True,
        ) as process:
            yield process
        return
    gate = gate_command(command)
    with WindowsJob() as job:
        with subprocess.Popen(
            gate,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.STDOUT,
            shell=False,
        ) as process:
            try:
                job.assign(process.pid)
                process.stdin.write(b"G")
                process.stdin.close()
                yield process
            finally:
                try:
                    job.close()
                finally:
                    if process.poll() is None:
                        process.kill()
                    process.wait()
