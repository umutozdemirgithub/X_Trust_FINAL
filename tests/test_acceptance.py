import importlib.util
from pathlib import Path
import zipfile
import pytest

spec = importlib.util.spec_from_file_location(
    "acceptance", Path(__file__).parents[1] / "scripts/acceptance.py"
)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


@pytest.mark.parametrize("failure", [None, "QUALITY"])
def test_evidence(tmp_path, failure):
    (tmp_path / "SOURCE_MANIFEST.json").write_text("{}")

    def runner(root, stage, log):
        log.write_text(stage)
        return int(stage == failure)

    output = tmp_path / "evidence.zip"
    report = a.collect(tmp_path, output, runner)
    assert report["product_acceptance"] == "PENDING_INDEPENDENT_REVIEW"
    assert report["automated_status"] == ("FAILED" if failure else "PASS")
    with zipfile.ZipFile(output) as z:
        assert "acceptance.json" in z.namelist()
        assert ("BUILD_EXE.log" in z.namelist()) == (failure is None)
    with pytest.raises(FileExistsError):
        a.collect(tmp_path, output, runner)
