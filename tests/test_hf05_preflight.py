"""Offline manifest and wheel audit tests using synthetic, non-installable files."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from hf05_preflight import audit_wheels, digest, verify_source, build_manifest


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.wheels=self.root/"wheels"
        self.wheels.mkdir()
        self.wheel=self.wheels/"torch-2.10.0+cpu-cp311-cp311-win_amd64.whl"
        self.wheel.write_bytes(b"not an installable wheel; test fixture")
        self.lock=self.root/"lock"
        self.lock.write_text(f"torch==2.10.0 --hash=sha256:{digest(self.wheel)}\n")

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_wheel_hash_and_local_version(self):
        result=audit_wheels(self.lock,self.wheels)
        self.assertEqual(result["wheel_count"],1)
        self.assertEqual(result["wheels"]["torch"]["sha256"],digest(self.wheel))

    def test_tamper_missing_extra_rejected(self):
        original=self.wheel.read_bytes()
        self.wheel.write_bytes(b"tampered")
        with self.assertRaises(ValueError):audit_wheels(self.lock,self.wheels)
        self.wheel.unlink()
        with self.assertRaises(ValueError):audit_wheels(self.lock,self.wheels)
        self.wheel.write_bytes(original)
        extra=self.wheels/"extra-1.0-py3-none-any.whl"
        extra.write_bytes(b"extra")
        with self.assertRaises(ValueError):audit_wheels(self.lock,self.wheels)

    def test_source_path_and_hash(self):
        target=self.root/"a.txt"
        target.write_text("A")
        manifest=self.root/"SOURCE_MANIFEST.json"
        manifest.write_text(json.dumps({"a.txt":digest(target)}))
        self.assertEqual(verify_source(self.root)["files"],1)
        target.write_text("B")
        with self.assertRaises(ValueError):verify_source(self.root)
        manifest.write_text(json.dumps({"../outside": "0"*64}))
        with self.assertRaises(ValueError):verify_source(self.root)

    def test_build_manifest(self):
        result=build_manifest(self.wheels)
        self.assertEqual(result[self.wheel.name]["sha256"],digest(self.wheel))


if __name__=="__main__":
    unittest.main()
