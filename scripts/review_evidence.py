"""Verify evidence consistency, not authenticity or product acceptance."""

import hashlib
import json
from pathlib import Path
import sys
import zipfile

from acceptance import STAGES


def review(evidence, manifest):
    with zipfile.ZipFile(evidence) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or any(
            i.file_size > 64 * 1024**2 for i in archive.infolist()
        ):
            raise ValueError("Duplicate or oversized evidence member")
        report = json.loads(archive.read("acceptance.json"))
        if (
            report["source_manifest_sha256"]
            != hashlib.sha256(manifest.read_bytes()).hexdigest()
        ):
            raise ValueError("Manifest mismatch")
        if report["product_acceptance"] != "PENDING_INDEPENDENT_REVIEW":
            raise ValueError("Unauthorized acceptance status")
        records = report["stages"]
        if tuple(r["stage"] for r in records) != STAGES:
            raise ValueError("Stage sequence mismatch")
        expected = {"acceptance.json"}
        blocked = False
        for record in records:
            status = record["status"]
            if blocked:
                if status != "NOT RUN" or set(record) != {"stage", "status"}:
                    raise ValueError("Invalid blocked stage")
                continue
            code = record["exit_code"]
            if (
                status not in ("PASS", "FAILED")
                or (code is not None and type(code) is not int)
                or (status == "PASS") != (code == 0)
            ):
                raise ValueError("Invalid exit status")
            name = record["stage"] + ".log"
            expected.add(name)
            if hashlib.sha256(archive.read(name)).hexdigest() != record["log_sha256"]:
                raise ValueError("Log hash mismatch")
            blocked = status == "FAILED"
        if set(names) != expected or report["automated_status"] != (
            "FAILED" if blocked else "PASS"
        ):
            raise ValueError("Evidence inventory or status mismatch")
    return {
        "integrity": "PASS",
        "automated_status": report["automated_status"],
        "product_acceptance": "PENDING_INDEPENDENT_REVIEW",
    }


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
