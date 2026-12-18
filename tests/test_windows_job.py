import os
import subprocess
import sys
import pytest
from xtrust.infrastructure.windows_job import WindowsJob


@pytest.mark.skipif(os.name == "nt", reason="Non-Windows guard")
def test_non_windows_guard():
    with pytest.raises(OSError):
        WindowsJob()


@pytest.mark.skipif(os.name != "nt", reason="Requires Windows kernel")
def test_job_close_terminates_process():
    with subprocess.Popen(
        [sys.executable, "-S", "-c", "import time; time.sleep(60)"]
    ) as child:
        try:
            with WindowsJob() as job:
                job.assign(child.pid)
            child.wait(timeout=5)
        finally:
            if child.poll() is None:
                child.kill()
