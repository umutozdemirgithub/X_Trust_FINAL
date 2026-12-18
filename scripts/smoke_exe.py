"""Bounded packaged UI smoke checks at simulated Qt scaling factors."""

import json
import os
from pathlib import Path
import subprocess
import tempfile


def validate(report, scale):
    return (
        report["visible"] is True
        and report["modules"] == 15
        and abs(report["device_pixel_ratio"] - scale) < 0.05
        and report["width"] >= report["minimum_width"]
        and report["height"] >= report["minimum_height"]
    )


def main():
    exe = Path(__file__).resolve().parents[1] / "dist/XTrust/XTrust.exe"
    if not exe.is_file() or not exe.with_name("XTrustGate.exe").is_file():
        raise SystemExit("Packaged executables missing")
    with tempfile.TemporaryDirectory() as tmp:
        for scale in (1.0, 1.25, 1.5, 1.75, 2.0):
            report = Path(tmp) / f"{scale}.json"
            env = dict(
                os.environ,
                QT_SCALE_FACTOR=str(scale),
                QT_SCREEN_SCALE_FACTORS="1",
                QT_SCALE_FACTOR_ROUNDING_POLICY="PassThrough",
            )
            result = subprocess.run(
                [str(exe), "--smoke-test", str(report)],
                env=env,
                timeout=30,
                check=False,
            )
            if result.returncode or not report.is_file():
                raise SystemExit(f"Smoke failed at {scale}")
            data = json.loads(report.read_text(encoding="utf-8"))
            print(json.dumps({"requested_scale": scale, **data}), flush=True)
            if not validate(data, scale):
                raise SystemExit(f"Smoke assertion failed at {scale}")


if __name__ == "__main__":
    main()
