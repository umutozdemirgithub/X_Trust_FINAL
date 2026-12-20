"""Bounded native QML startup matrix, at simulated scaling (not physical DPI)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SCALES=(1.0,1.25,1.5,1.75,2.0)
RELEASE="HF06-K13-CANDIDATE"

def validate(report, scale):
    required={"preprocessingPane","modelPane","cnnTrainingPane","scientificAuditPanel"}
    return (report["release"]==RELEASE and RELEASE in report["title"]
            and report["visible"] is True and report["workflow_ready"] is True
            and set(report["required_objects"])==required and all(report["required_objects"].values())
            and set(report["workflow_status"])=={"prep","model","comparison","cnn","multi","validation","science","search"}
            and set(report["workflow_status"].values())=={"NOT_RUN"}
            and report["width"]>=report["minimum_width"] and report["height"]>=report["minimum_height"]
            and abs(report["device_pixel_ratio"]-scale)<.05)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exe",type=Path)
    args=parser.parse_args()
    if args.exe and not args.exe.is_file():
        raise ValueError("Packaged EXE missing")
    root=Path(__file__).resolve().parents[1]
    cmd=[str(args.exe.resolve())] if args.exe else [sys.executable,"-m","xtrust.ui.quick"]
    with tempfile.TemporaryDirectory(prefix="xtrust-startup-") as tmp:
        for scale in SCALES:
            path=Path(tmp)/f"startup-{scale}.json"
            env=dict(os.environ,PYTHONPATH=str(root/"src"),QT_QPA_PLATFORM="offscreen",
                     QT_SCALE_FACTOR=str(scale),QT_SCREEN_SCALE_FACTORS="1",
                     QT_SCALE_FACTOR_ROUNDING_POLICY="PassThrough")
            env.pop("QT_AUTO_SCREEN_SCALE_FACTOR",None)
            run=subprocess.run(cmd+["--startup-smoke-report",str(path)],cwd=root,env=env,timeout=45)
            if run.returncode or not path.is_file():
                raise ValueError(f"Startup failed at {scale}: {run.returncode}")
            report=json.loads(path.read_text(encoding="utf-8"))
            if not validate(report,scale):
                raise ValueError(f"Startup report mismatch at {scale}: {report}")
            print(json.dumps({"simulated_scale":scale,**report}),flush=True)
    print("HF06-K13 STARTUP MATRIX 5/5 PASS")

if __name__=="__main__":
    main()
