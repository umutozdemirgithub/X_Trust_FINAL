import os
import sys
import time
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from xtrust.ui.task_panel import TaskPanel


def test_panel_completion(tmp_path):
    app = QApplication.instance() or QApplication([])
    panel = TaskPanel([sys.executable, "-c", "print(42)"], tmp_path)
    try:
        panel.start()
        deadline = time.monotonic() + 5
        while panel.future is not None and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        assert panel.status.text().startswith("COMPLETE")
        assert panel.start_button.isEnabled()
        assert not panel.cancel_button.isEnabled()
    finally:
        panel.controller.close()
