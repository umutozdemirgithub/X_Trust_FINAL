"""Offline HF05 acceptance evidence: verify source and every approved wheel."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from check_lock import ENTRY, validate_lock


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def verify_source(root):
    root = root.resolve()
    manifest = json.loads((root / "SOURCE_MANIFEST.json").read_text(encoding="utf-8"))
    if not manifest:
        raise ValueError("Empty source manifest")
    for name, expected in manifest.items():
        rel = Path(name)
        path = root / rel
        if rel.is_absolute() or ".." in rel.parts or not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError(f"Invalid manifest path: {name}")
        if digest(path) != expected:
            raise ValueError(f"Source hash mismatch: {name}")
    return {"files":len(manifest), "manifest_sha256":digest(root / "SOURCE_MANIFEST.json")}


def audit_wheels(lock, wheelhouse):
    entries = {}
    for line in lock.read_text(encoding="utf-8").replace("\\\n"," ").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            raise ValueError("Invalid lock entry")
        name = norm(match[1])
        if name in entries:
            raise ValueError(f"Duplicate lock entry: {name}")
        entries[name] = match[2], set(re.findall(r"sha256:([0-9a-f]{64})",match[3]))
    if not entries:
        raise ValueError("Empty wheel lock")
    wheels = {}
    for path in sorted(wheelhouse.iterdir()):
        if not path.is_file() or path.is_symlink() or path.suffix != ".whl":
            raise ValueError(f"Unexpected wheelhouse entry: {path.name}")
        parts = path.stem.split("-")
        if len(parts) not in (5,6):
            raise ValueError(f"Invalid wheel filename: {path.name}")
        name, version = norm(parts[0]), parts[1]
        if name not in entries or name in wheels:
            raise ValueError(f"Unexpected or duplicate wheel: {path.name}")
        pinned, hashes = entries[name]
        if version != pinned and not ("+" not in pinned and version.split("+")[0] == pinned):
            raise ValueError(f"Wheel version mismatch: {path.name}")
        sha = digest(path)
        if sha not in hashes:
            raise ValueError(f"Wheel hash mismatch: {path.name}")
        wheels[name] = {"file":path.name,"sha256":sha,"bytes":path.stat().st_size}
    if set(entries) != set(wheels):
        raise ValueError(f"Missing locked wheels: {sorted(set(entries)-set(wheels))}")
    return {"lock_sha256":digest(lock),"wheel_count":len(wheels),"wheels":wheels}


def build_manifest(root):
    return {p.relative_to(root).as_posix():{"sha256":digest(p),"bytes":p.stat().st_size}
            for p in sorted(root.rglob("*")) if p.is_file()}


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="action",required=True)
    verify=sub.add_parser("verify")
    verify.add_argument("root",type=Path)
    verify.add_argument("lock",type=Path)
    verify.add_argument("wheelhouse",type=Path)
    build=sub.add_parser("build")
    build.add_argument("root",type=Path)
    args=parser.parse_args()
    if args.action=="verify":
        if sys.platform!="win32" or sys.version_info[:2]!=(3,11) or sys.maxsize<=2**32:
            raise ValueError("Windows Python 3.11 x64 required")
        validate_lock(args.lock)
        result={"source":verify_source(args.root),"dependencies":audit_wheels(args.lock,args.wheelhouse)}
        if result["dependencies"]["wheel_count"]!=56 or "torch" not in result["dependencies"]["wheels"]:
            raise ValueError("Expected the previously approved 56-wheel E01/E02 store")
    else:
        result=build_manifest(args.root)
        if not result or "XTrustCNN.exe" not in result:
            raise ValueError("Build missing")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
