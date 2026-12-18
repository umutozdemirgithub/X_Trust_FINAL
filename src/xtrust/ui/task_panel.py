"""Qt main-thread polling adapter for the application task controller."""

from pathlib import Path
from concurrent.futures import Future
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QProgressBar
from xtrust.application.tasks import TaskController
from xtrust.application.runtime import Result
from xtrust.domain.state import State
from xtrust.ui.presentation import tr, state_text


class TaskPanel(QWidget):
    def __init__(self, command: list[str], log_dir: Path):
        super().__init__()
        self.controller = TaskController()
        self.command = command
        self.log_dir = log_dir
        self.future: Future[Result] | None = None
        self.closing = False
        layout = QVBoxLayout(self)
        self.language = "en"
        self.state = State.READY
        self.detail = ""
        self.cancelling = False
        self.status = QLabel()
        self.render_status()
        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.start_button = QPushButton("Run diagnostics")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        for widget in (
            self.status,
            self.progress,
            self.start_button,
            self.cancel_button,
        ):
            layout.addWidget(widget)
        self.start_button.clicked.connect(self.start)
        self.cancel_button.clicked.connect(self.cancel)
        self.resources = QLabel("CPU / RAM: unavailable")
        layout.addWidget(self.resources)
        self.monitor = None
        try:
            from xtrust.application.runtime import ResourceMonitor

            self.monitor = ResourceMonitor()
        except (ImportError, OSError):
            pass
        self.resource_timer = QTimer(self)
        self.resource_timer.timeout.connect(self.refresh_resources)
        self.resource_timer.start(1000)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.poll)

    def render_status(self):
        label = (
            tr("cancelling", self.language)
            if self.cancelling
            else state_text(self.state, self.language)
        )
        detail = (
            tr("diagnostics", self.language)
            if self.state == State.READY
            else self.detail
        )
        self.status.setText(f"{label} — {detail}" if detail else label)

    def set_language(self, language: str):
        self.start_button.setText(tr("start", language))
        self.cancel_button.setText(tr("cancel", language))
        self.language = language
        self.render_status()
        self.refresh_resources()

    def set_status(self, state: State, detail: str = ""):
        self.state, self.detail, self.cancelling = state, detail, False
        self.render_status()

    def refresh_resources(self):
        if self.monitor is None:
            self.resources.setText(tr("unavailable", self.language))
            return
        try:
            sample = self.monitor.sample()
            self.resources.setText(
                f"CPU {sample.cpu_percent:.1f}% | RAM {sample.ram_percent:.1f}%"
            )
        except Exception:
            self.resources.setText(tr("unavailable", self.language))

    def start(self):
        from uuid import uuid4

        if self.closing or self.future is not None:
            return
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            self.future = self.controller.start(
                self.command, 15, self.log_dir / f"{uuid4().hex}.log"
            )
        except Exception as exc:
            self.set_status(State.FAILED, type(exc).__name__)
            return
        self.set_status(State.RUNNING)
        self.progress.setRange(0, 0)
        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.timer.start()

    def cancel(self):
        if self.controller.cancel():
            self.cancelling = True
            self.render_status()
            self.cancel_button.setEnabled(False)

    def poll(self):
        if self.future is None or not self.future.done():
            return
        try:
            result = self.future.result()
            self.set_status(result.state, f"{result.elapsed:.2f} s")
            success = result.state.value == "COMPLETE"
        except Exception as exc:
            self.set_status(State.FAILED, type(exc).__name__)
            success = False
        self.future = None
        self.timer.stop()
        self.progress.setRange(0, 1)
        self.progress.setValue(int(success))
        self.start_button.setEnabled(not self.closing)
        self.cancel_button.setEnabled(False)
        if self.closing:
            self.window().close()

    def request_close(self) -> bool:
        self.closing = True
        self.start_button.setEnabled(False)
        if self.future is not None:
            self.cancel()
            return False
        self.controller.close()
        return True
