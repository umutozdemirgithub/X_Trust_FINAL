import argparse
import json
from pathlib import Path
from xtrust.infrastructure.sync import reconcile

parser = argparse.ArgumentParser(
    description="Compare local checkpoint with independently retrieved remote metadata"
)
for name in ("root", "manifest", "artifacts", "remote"):
    parser.add_argument(name, type=Path)
a = parser.parse_args()
print(
    json.dumps(
        reconcile(
            a.root,
            a.manifest,
            a.artifacts,
            json.loads(a.remote.read_text(encoding="utf-8")),
        ),
        indent=2,
    )
)
