"""Use unique, project-local pytest temp space. Never modify Windows ACLs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

def main():
    root=Path(__file__).resolve().parents[1]
    parent=root/".validation"
    parent.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="pytest-",dir=parent) as temp:
        return subprocess.call([sys.executable,"-m","pytest","-q",*sys.argv[1:],
                                "--basetemp",str(Path(temp)/"data")],cwd=root)

if __name__=="__main__":
    raise SystemExit(main())
