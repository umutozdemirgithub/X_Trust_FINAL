import base64
import csv
import io
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from zipfile import ZipFile

from xtrust.application.provenance import make_provenance, chart_provenance
from xtrust.application.comparison_export import export_comparison
from xtrust.science.cnn_reporting import arena_csv, arena_summary, prediction_series
from xtrust.ui.chart_export import write_chart_png, embed_provenance

PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aR1sAAAAASUVORK5CYII="


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.run = make_provenance("comparison", "A"*64, {"seed":42,"model":"ridge"}, "upstream")

    def test_canonical_config_hash_and_run_identity(self):
        other = make_provenance("comparison", "a"*64, {"model":"ridge","seed":42}, "upstream")
        self.assertEqual(other["configuration_sha256"], self.run["configuration_sha256"])
        self.assertNotEqual(other["run_id"], self.run["run_id"])
        self.assertEqual(self.run["source_sha256"], "a"*64)
        self.assertEqual(self.run["upstream_run_id"], "upstream")

    def test_invalid_config_or_fingerprint(self):
        for fingerprint, config in [("bad", {}),("a"*64, {"x":float("nan")})]:
            with self.assertRaises(ValueError):
                make_provenance("cnn", fingerprint, config)

    def test_chart_descriptor_is_hashed_not_embedded(self):
        meta = chart_provenance(self.run, "Grafik", '{"points":[[1,2]],"kind":"scatter"}')
        self.assertNotIn("points", meta)
        self.assertEqual(meta["run"]["run_id"], self.run["run_id"])
        self.assertEqual(meta["descriptor_sha256"], chart_provenance(self.run,"Grafik",'{"kind":"scatter","points":[[1,2]]}')["descriptor_sha256"])

    def test_png_integrity_and_exclusive_export(self):
        meta = chart_provenance(self.run,"Grafik",'{"kind":"line"}')
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"plot.png"
            write_chart_png(path, PNG, meta)
            raw = path.read_bytes()
            offset = 8
            found = []
            while offset < len(raw):
                size = struct.unpack_from(">I", raw, offset)[0]
                kind = raw[offset+4:offset+8]
                data = raw[offset+8:offset+8+size]
                if kind == b"tEXt":
                    self.assertEqual(zlib.crc32(kind+data)&0xffffffff, struct.unpack_from(">I",raw,offset+8+size)[0])
                    found.append(json.loads(data.split(b"\0",1)[1]))
                offset += 12+size
            self.assertEqual(found,[meta])
            self.assertEqual(raw[-12:],base64.b64decode(PNG.split(",",1)[1])[-12:])
            with self.assertRaises(FileExistsError):
                write_chart_png(path,PNG,meta)
            with self.assertRaises(ValueError):
                embed_provenance(raw,meta)
            with self.assertRaises(ValueError):
                embed_provenance(raw[:-5],meta)
            self.assertEqual(path.read_bytes(),raw)

    def test_comparison_all_formats(self):
        result = {"kind":"comparison","task":"regression","mode":"holdout","seed":42,
                  "metrics":["MAE"],"rows":[{"model":"Ridge","values":{"MAE":1},"fold_mean":{"MAE":1},"fold_sd":{"MAE":None}}],
                  "statistics":{"distributions":{"MAE":[{"model":"Ridge","values":[1]}]},"interpretation":"descriptive"},
                  "provenance":self.run}
        with tempfile.TemporaryDirectory() as td:
            for fmt in ("json","csv","xlsx"):
                p = Path(td)/("report."+fmt)
                export_comparison(result,p)
                previous = p.read_bytes()
                with self.assertRaises(FileExistsError):
                    export_comparison(result,p)
                self.assertEqual(previous,p.read_bytes())
                if fmt=="json":
                    self.assertEqual(json.loads(previous)["provenance"],self.run)
                elif fmt=="csv":
                    row = next(csv.DictReader(io.StringIO(previous.decode("utf-8-sig"))))
                    self.assertEqual(row["Run ID"],self.run["run_id"])
                    self.assertEqual(row["Source SHA-256"],"a"*64)
                else:
                    with ZipFile(p) as z:
                        self.assertIsNone(z.testzip())
                        self.assertIn(self.run["run_id"].encode(),z.read("xl/worksheets/sheet3.xml"))

    def test_single_cnn_is_not_arena(self):
        report = {"manifest":{"task":"regression"},"folds":[{"metrics":{"rmse":1.0},"predictions":[2],"truth":[1],"target_indices":[8]}]}
        self.assertEqual(arena_summary(report),[])
        self.assertEqual(prediction_series(report)[0]["prediction"],[2])
        with self.assertRaises(ValueError):
            arena_csv(report)

    def test_sequence_csv_identity(self):
        report = {"provenance":self.run,"folds":[{"metrics":{},"predictions":{"cnn":[2]},"truth":[1],"target_indices":[8]}]}
        row = next(csv.DictReader(io.StringIO(arena_csv(report))))
        self.assertEqual(row["run_id"],self.run["run_id"])
        self.assertEqual(row["target_index"],"8")


if __name__ == "__main__":
    unittest.main()
