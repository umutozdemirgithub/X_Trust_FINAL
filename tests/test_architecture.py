from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
audit = runpy.run_path(str(ROOT / "scripts/check_architecture.py"))["audit"]


def test_current_boundaries():
    assert audit(ROOT / "src/xtrust") == []


def test_science_qt(tmp_path):
    (tmp_path / "science").mkdir()
    (tmp_path / "science/a.py").write_text("from PySide6 import QtCore")
    assert len(audit(tmp_path)) == 1


def test_relative_boundary(tmp_path):
    (tmp_path / "domain").mkdir()
    (tmp_path / "domain/a.py").write_text("from ..ui import main")
    assert len(audit(tmp_path)) == 1


def test_ui_infrastructure(tmp_path):
    (tmp_path / "ui").mkdir()
    (tmp_path / "ui/a.py").write_text("import xtrust.infrastructure.worker")
    assert len(audit(tmp_path)) == 1
