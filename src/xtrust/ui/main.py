import sys
from pathlib import Path
from xtrust.ui.task_panel import TaskPanel
from xtrust.ui.data_hub import DataHub
from xtrust.application.runtime import packaged_helper
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QListWidget,
    QLabel,
    QComboBox,
    QPushButton,
    QFrame,
)

from xtrust.ui.presentation import MODULES, tr, theme


class MainWindow(QMainWindow):
    tasks: TaskPanel
    hub: DataHub

    def closeEvent(self, event):
        if self.hub.worker and self.hub.worker.isRunning():
            event.ignore()
            return
        if self.tasks.request_close():
            event.accept()
        else:
            event.ignore()


def main() -> int:
    if "--diagnostics-worker" in sys.argv:
        import platform
        import json

        print(json.dumps({"python": sys.version, "platform": platform.platform()}))
        return 0
    app = QApplication(sys.argv)
    window = MainWindow()
    window.setWindowTitle("X-Trust — S001B-01 Data Hub")
    window.resize(1280, 800)
    root = QWidget()
    layout = QHBoxLayout(root)
    sidebar = QListWidget()
    sidebar.setMinimumWidth(230)
    sidebar.setMaximumWidth(290)
    rail = QVBoxLayout()
    brand = QLabel("X-TRUST")
    brand.setObjectName("brand")
    rail.addWidget(brand)
    edition = QLabel("PREMIUM / RESEARCH STUDIO")
    edition.setObjectName("muted")
    rail.addWidget(edition)
    rail.addWidget(sidebar, 1)
    layout.addLayout(rail)
    panel = QVBoxLayout()
    toolbar = QHBoxLayout()
    nav = QPushButton()
    nav.clicked.connect(lambda: sidebar.setVisible(not sidebar.isVisible()))
    toolbar.addWidget(nav)
    toolbar.addStretch()
    mode = QComboBox()
    toolbar.addWidget(mode)
    language = QComboBox()
    language.addItems(["English", "Türkçe"])
    toolbar.addWidget(language)
    toggle = QPushButton()
    toolbar.addWidget(toggle)
    panel.addLayout(toolbar)
    title = QLabel()
    title.setObjectName("heading")
    panel.addWidget(title)
    status = QLabel()
    status.setObjectName("muted")
    status.setWordWrap(True)
    panel.addWidget(status)
    command = (
        [str(packaged_helper()), "--diagnostics-worker"]
        if getattr(sys, "frozen", False)
        else [sys.executable, "-m", "xtrust.ui.main", "--diagnostics-worker"]
    )
    window.tasks = TaskPanel(command, Path.home() / ".xtrust" / "logs")
    panel.addWidget(window.tasks)
    window.tasks.hide()
    window.hub = DataHub()
    panel.addWidget(window.hub, 1)

    layout.addLayout(panel, 1)
    advisor = QFrame()
    advisor.setObjectName("surface")
    advisor.setMinimumWidth(190)
    advisor.setMaximumWidth(240)
    advisor_layout = QVBoxLayout(advisor)
    advisor_title = QLabel()
    advice = QLabel()
    advice.setWordWrap(True)
    advisor_layout.addWidget(advisor_title)
    advisor_title.setObjectName("section")
    advisor_layout.addWidget(advice)
    insights = QLabel()
    insights.setWordWrap(True)
    advisor_layout.addWidget(insights)
    def update_insights(data):
        if data is None:
            insights.clear()
            return
        turkish = language.currentIndex() == 1
        missing = sum(data['missing'])
        duplicates = data['duplicates']
        insights.setText((f"Eksik hücre: {missing}\n\nTekrar: {duplicates}\n\nOtomatik silme uygulanmadı." if turkish else f"Missing cells: {missing}\n\nDuplicate rows: {duplicates}\n\nNo automatic deletion applied."))
    window.hub.profile_changed.connect(update_insights)
    advisor_layout.addStretch()
    layout.addWidget(advisor)

    def refresh_language():
        lang = "tr" if language.currentIndex() == 1 else "en"
        index = max(0, sidebar.currentRow())
        selected_mode = max(0, mode.currentIndex())
        sidebar.clear()
        sidebar.addItems([pair[int(lang == "tr")] for pair in MODULES])
        sidebar.setCurrentRow(index)
        mode.clear()
        mode.addItems([tr(key, lang) for key in ("guided", "auto", "expert")])
        mode.setCurrentIndex(selected_mode)
        window.tasks.set_language(lang)
        window.hub.set_language(lang)
        for widget, key in (
            (status, "pending"),
            (advisor_title, "advisor"),
            (advice, "advice"),
            (nav, "nav"),
            (toggle, "theme"),
            (window.tasks.start_button, "start"),
            (window.tasks.cancel_button, "cancel"),
        ):
            widget.setText(tr(key, lang))

    sidebar.currentTextChanged.connect(title.setText)
    def navigate(i):
        window.hub.setVisible(i == 0)
        window.tasks.setVisible(i == 14)
        status.setVisible(i != 0)
    sidebar.currentRowChanged.connect(navigate)
    language.currentIndexChanged.connect(refresh_language)
    refresh_language()
    app.setStyleSheet(theme(True))
    toggle.clicked.connect(
        lambda: app.setStyleSheet(theme(app.styleSheet() != theme(True)))
    )
    window.statusBar().showMessage("X-Trust PREMIUM | Local workspace | S001B-01 HF03")
    window.setCentralWidget(root)
    window.show()
    if "--smoke-test" in sys.argv:
        from PySide6.QtCore import QTimer
        import json

        output = Path(sys.argv[sys.argv.index("--smoke-test") + 1])

        def finish_smoke():
            report = {
                "visible": window.isVisible(),
                "modules": sidebar.count(),
                "device_pixel_ratio": window.devicePixelRatioF(),
                "width": window.width(),
                "height": window.height(),
                "minimum_width": window.minimumSizeHint().width(),
                "minimum_height": window.minimumSizeHint().height(),
            }
            output.write_text(json.dumps(report), encoding="utf-8")
            app.exit(0 if report["visible"] and report["modules"] == 15 else 1)

        QTimer.singleShot(500, finish_smoke)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
