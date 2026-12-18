"""Collect acceptance evidence without granting product acceptance."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone

STAGES = ("INSTALL", "QUALITY", "VALIDATE", "BUILD_EXE", "SMOKE_EXE")


def collect(root, output, runner, stages=STAGES):
    if output.exists():
        raise FileExistsError(output)
    records = []
    blocked = False
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for stage in stages:
            log = work / (stage + ".log")
            if blocked:
                records.append({"stage": stage, "status": "NOT RUN"})
                continue
            try:
                code = runner(root, stage, log)
                status = "PASS" if code == 0 else "FAILED"
            except (OSError, subprocess.TimeoutExpired) as exc:
                with log.open("a", encoding="utf-8") as stream:
                    stream.write("\n" + type(exc).__name__)
                code, status = None, "FAILED"
            records.append(
                {
                    "stage": stage,
                    "status": status,
                    "exit_code": code,
                    "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
                }
            )
            blocked = status != "PASS"
        report = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "source_manifest_sha256": hashlib.sha256(
                (root / "SOURCE_MANIFEST.json").read_bytes()
            ).hexdigest(),
            "stages": records,
            "automated_status": "FAILED" if blocked else "PASS",
            "product_acceptance": "PENDING_INDEPENDENT_REVIEW",
        }
        (work / "acceptance.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
        with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(work.iterdir()):
                archive.write(path, path.name)
    return report


def run_stage(root, stage, log):
    with log.open("wb") as stream:
        return subprocess.run(
            ["cmd.exe", "/d", "/c", stage + ".bat"],
            cwd=root,
            stdout=stream,
            stderr=subprocess.STDOUT,
            timeout=3600,
            check=False,
        ).returncode


if __name__ == "__main__":
    if os.name != "nt" or sys.version_info[:2] != (3, 11):
        raise SystemExit("Windows Python 3.11 required")
    root = Path(__file__).resolve().parents[1]
    output = Path(sys.argv[1]).resolve()
    result = collect(root, output, run_stage)
    print(output)
    raise SystemExit(result["automated_status"] != "PASS")
