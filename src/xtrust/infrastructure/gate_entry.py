"""Console helper for gated execution and packaged diagnostics."""

import json
import platform
import subprocess
import sys


def main() -> int:
    args = sys.argv[1:]
    if args == ["--diagnostics-worker"]:
        print(json.dumps({"python": sys.version, "platform": platform.platform()}))
        return 0
    if len(args) < 2 or args[0] != "--gate":
        return 125
    if sys.stdin.buffer.read(1) != b"G":
        return 125
    return subprocess.call(args[1:], stdin=subprocess.DEVNULL, shell=False)


if __name__ == "__main__":
    sys.exit(main())
