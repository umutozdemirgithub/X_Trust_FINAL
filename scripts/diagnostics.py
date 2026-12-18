import json
import platform
import shutil
import sys
from pathlib import Path

print(
    json.dumps(
        {
            "python": sys.version,
            "platform": platform.platform(),
            "free_disk_bytes": shutil.disk_usage(Path.cwd()).free,
            "git_available": shutil.which("git") is not None,
        },
        indent=2,
    )
)
