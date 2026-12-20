"""HF06-K13 unified fail-closed source/Windows evidence runner.

No automatic install, network, deletion of previous builds or promotion.
Optional build is Windows-only and uses a fresh sibling build directory.
"""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

from check_lock import ENTRY, validate_lock
from hf05_preflight import verify_source, digest, norm, build_manifest

ROOT=Path(__file__).resolve().parents[1]
RELEASE="HF06-K13-CANDIDATE"
QML_STAGES=(
    "qml_smoke","preprocessing_smoke","advanced_preprocessing_smoke","fitted_validation_smoke",
    "feature_selection_smoke","science_smoke","chart_smoke","model_training_smoke",
    "advanced_model_smoke","boosting_smoke","comparison_smoke","combo_interaction_smoke",
    "imbalance_qml_smoke","temporal_qml_smoke","modes_qml_smoke","studio_qml_smoke",
    "scientific_audit_qml_smoke","cnn_workflow_smoke","candidate_multi_qml_smoke","model_search_qml_smoke","training_studio_qml_smoke",
)
CORE_STAGES=("source_manifest","architecture","lock","environment","regression","startup_matrix")
BUILD_STAGES=("native_build","packaged_startup","build_manifest")

def verify_candidate(root):
    root=root.resolve()
    v=verify_source(root)
    manifest=json.loads((root/"SOURCE_MANIFEST.json").read_text(encoding="utf-8"))
    # Source trees must not pick up unmanifested code or symbolic links.
    for base in ("src","tests","scripts"):
        for path in (root/base).rglob("*"):
            relative=path.relative_to(root)
            if "__pycache__" in relative.parts or path.suffix in (".pyc",".pyo"):
                continue
            if path.is_symlink():
                raise ValueError(f"Symlink in source: {relative}")
            if path.is_file() and relative.as_posix() not in manifest:
                raise ValueError(f"Unmanifested source: {relative}")
    for p in manifest:
        path=root/p
        if any(q.is_symlink() for q in (path,*path.parents) if q!=root and q.is_relative_to(root)):
            raise ValueError(f"Symlink in manifest: {p}")
    return v

def environment(target, root=ROOT):
    names=("numpy","pandas","scipy","scikit-learn","imbalanced-learn","sklearn-compat",
           "PySide6","torch","xgboost","lightgbm","catboost","pytest")
    packages={name:version(name) for name in names}
    if target=="windows":
        if sys.platform!="win32" or sys.version_info[:3]!=(3,11,9) or sys.maxsize<=2**32:
            raise ValueError("Windows x64 Python 3.11.9 required")
        for line in (root/"requirements-win311.lock").read_text(encoding="utf-8").replace("\\\n"," ").splitlines():
            line=line.strip()
            if not line or line.startswith("#"):continue
            match=ENTRY.fullmatch(line)
            if not match:raise ValueError("Invalid dependency lock")
            installed=version(norm(match[1]))
            if installed!=match[2]:
                raise ValueError(f"Installed dependency mismatch: {match[1]} expected {match[2]}, got {installed}")
        if packages["torch"].split("+")[0]!="2.10.0":
            raise ValueError("Previously approved Torch 2.10.0 runtime required")
    return dict(python=platform.python_version(),platform=platform.platform(),packages=packages,
                target=target,physical_windows="PENDING_INDEPENDENT_REVIEW")

def stage_names(build=False):
    return CORE_STAGES+QML_STAGES+(BUILD_STAGES if build else ())

def build_command(output):
    # Dedicated new bundle; existing legacy build trees untouched.
    command=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--windowed","--onedir",
             "--name","XTrust","--paths",str(ROOT/"src"),"--distpath",str(output/"dist"),
             "--workpath",str(output/"work"),"--specpath",str(output/"spec")]
    for pkg in ("numpy","scipy","sklearn","imblearn","sklearn_compat","torch","xgboost","lightgbm","catboost"):
        if pkg == "xgboost":
            command += [
                "--collect-data", "xgboost",
                "--collect-binaries", "xgboost",
                "--hidden-import", "xgboost.sklearn",
                "--hidden-import", "xgboost.compat",
                "--hidden-import", "xgboost.core",
                "--exclude-module", "xgboost.testing",
            ]
        else:
            command += ["--collect-all",pkg]
    for pkg in ("numpy","scipy","scikit-learn","imbalanced-learn","sklearn-compat","torch","xgboost","lightgbm","catboost","pandas","PySide6"):
        command += ["--copy-metadata",pkg]
    command += ["--hidden-import","numpy._core._exceptions",
                "--add-data",str(ROOT/"src/xtrust/ui/Studio.qml")+";.",
                "--add-data",str(ROOT/"src/xtrust/ui/icons")+";icons",str(ROOT/"src/xtrust/ui/quick.py")]
    return command

def review_evidence(path,manifest_path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or any(i.file_size>64*1024**2 for i in infos):
            raise ValueError("Duplicate or oversized evidence member")
        r=json.loads(z.read("acceptance.json"))
        if r.get("schema")!="xtrust-hf06-k13-acceptance-v1" or r.get("release")!=RELEASE:
            raise ValueError("Wrong evidence schema")
        if r["source_manifest_sha256"]!=digest(manifest_path) or r["physical_acceptance"]!="PENDING_INDEPENDENT_REVIEW":
            raise ValueError("Source mismatch or unauthorized physical acceptance")
        if r["target"] not in ("source","windows") or type(r["build_requested"]) is not bool or (r["target"]=="source" and r["build_requested"]):
            raise ValueError("Invalid target or build claim")
        records=r["stages"]
        if tuple(row["stage"] for row in records)!=stage_names(r["build_requested"]):
            raise ValueError("Wrong stage inventory")
        blocked=False;expected={"acceptance.json"}
        for row in records:
            if blocked:
                if row!={"stage":row["stage"],"status":"NOT_RUN"}:raise ValueError("Invalid blocked stage")
                continue
            code=row["exit_code"];status=row["status"]
            if type(code) is not int or status not in ("PASS","FAIL") or (status=="PASS")!=(code==0):
                raise ValueError("Wrong stage status")
            name=row["stage"]+".log";expected.add(name)
            if hashlib.sha256(z.read(name)).hexdigest()!=row["log_sha256"]:
                raise ValueError("Log integrity mismatch")
            blocked=status=="FAIL"
        if set(names)!=expected or r["automated_status"]!=("FAIL" if blocked else "PASS"):
            raise ValueError("Evidence inventory/status mismatch")
    return {"integrity":"PASS","automated_status":r["automated_status"],"target":r["target"],
            "physical_acceptance":r["physical_acceptance"]}

def run(target,evidence,build=False):
    if target not in ("source","windows") or build and target!="windows":
        raise ValueError("Build is Windows-only")
    evidence=evidence.resolve()
    out=evidence.with_name(evidence.name+"_BUILD")
    archive=evidence.with_suffix(".zip")
    if evidence.exists() or archive.exists() or build and out.exists():
        raise FileExistsError("Evidence or build destination already exists")
    evidence.mkdir(parents=True,exist_ok=False)
    records=[];failed=False
    env=dict(os.environ,PYTHONPATH=str(ROOT/"src"),QT_QPA_PLATFORM="offscreen",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",
             MKL_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1")
    # Keep approved protocol fixtures isolated from real user profiles.
    sandbox=evidence/"runtime";sandbox.mkdir()
    env.update(XDG_DATA_HOME=str(sandbox/"data"),XDG_CONFIG_HOME=str(sandbox/"config"),
               APPDATA=str(sandbox/"roaming"),LOCALAPPDATA=str(sandbox/"local"))
    exe=out/"dist/XTrust/XTrust.exe"
    def commands(name):
        if name=="architecture":return [sys.executable,"scripts/check_architecture.py"]
        if name=="regression":return [sys.executable,"scripts/run_scientific_tests.py","-rs"]
        if name=="startup_matrix":return [sys.executable,"scripts/hf06_startup_matrix.py"]
        if name=="native_build":
            out.mkdir(exist_ok=False)
            return build_command(out)
        if name=="packaged_startup":return [sys.executable,"scripts/hf06_startup_matrix.py","--exe",str(exe)]
        return [sys.executable,"scripts/"+name+".py"]
    for name in stage_names(build):
        if failed:
            records.append({"stage":name,"status":"NOT_RUN"});continue
        p=evidence/(name+".log")
        code=0
        with p.open("xb") as stream:
            def output(value):
                stream.write((json.dumps(value,indent=2,ensure_ascii=True)+"\n").encode())
            try:
                if name=="source_manifest":output(verify_candidate(ROOT))
                elif name=="lock":
                    validate_lock(ROOT/"requirements-win311.lock")
                    output({"lock_sha256":digest(ROOT/"requirements-win311.lock"),"structural":"PASS"})
                elif name=="environment":
                    output(environment(target));stream.flush()
                    if target=="windows":
                        code=subprocess.run([sys.executable,"-m","pip","check"],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=120).returncode
                elif name=="build_manifest":
                    if not exe.is_file():raise ValueError("Native EXE missing")
                    output({"exe_sha256":digest(exe),"files":build_manifest(exe.parent)})
                else:
                    code=subprocess.run(commands(name),cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,
                                         timeout=3600 if name=="native_build" else 3600 if name=="regression" else 240).returncode
            except Exception as exc:
                output({"error":str(exc),"type":type(exc).__name__});code=1
        failed=code!=0
        records.append(dict(stage=name,status="FAIL" if failed else "PASS",exit_code=code,log_sha256=digest(p)))
        print(name,records[-1]["status"],flush=True)
    result=dict(schema="xtrust-hf06-k13-acceptance-v1",release=RELEASE,target=target,
                created_utc=datetime.now(timezone.utc).isoformat(),build_requested=build,
                source_manifest_sha256=digest(ROOT/"SOURCE_MANIFEST.json"),
                automated_status="FAIL" if failed else "PASS",physical_acceptance="PENDING_INDEPENDENT_REVIEW",stages=records)
    (evidence/"acceptance.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
        z.write(evidence/"acceptance.json","acceptance.json")
        for row in records:
            if row["status"]!="NOT_RUN":
                name=row["stage"]+".log";z.write(evidence/name,name)
    print(json.dumps(review_evidence(archive,ROOT/"SOURCE_MANIFEST.json")),flush=True)
    print("Evidence:",archive,flush=True)
    return 1 if failed else 0

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--target",choices=("source","windows"),default="source")
    parser.add_argument("--evidence",type=Path)
    parser.add_argument("--build",action="store_true")
    parser.add_argument("--review",type=Path)
    args=parser.parse_args()
    if args.review:
        print(json.dumps(review_evidence(args.review,ROOT/"SOURCE_MANIFEST.json"),indent=2));return 0
    if not args.evidence:parser.error("--evidence required")
    return run(args.target,args.evidence,args.build)

if __name__=="__main__":
    sys.exit(main())
