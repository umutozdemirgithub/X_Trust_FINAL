import sys
from pathlib import Path
import zipfile
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from acceptance import collect
from review_evidence import review


@pytest.mark.parametrize("fail", [False, True])
def test_review(tmp_path, fail):
    manifest = tmp_path / "SOURCE_MANIFEST.json"
    manifest.write_text("{}")
    evidence = tmp_path / "e.zip"

    def runner(root, stage, log):
        log.write_text(stage)
        return int(fail)

    collect(tmp_path, evidence, runner)
    assert review(evidence, manifest)["automated_status"] == (
        "FAILED" if fail else "PASS"
    )
    manifest.write_text("changed")
    with pytest.raises(ValueError, match="Manifest"):
        review(evidence, manifest)
    manifest.write_text("{}")
    with zipfile.ZipFile(evidence, "a") as z:
        z.writestr("extra.log", "extra")
    with pytest.raises(ValueError, match="inventory"):
        review(evidence, manifest)
